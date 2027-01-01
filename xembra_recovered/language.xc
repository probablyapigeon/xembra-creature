procedures LonkWorld version 1 {
  namespace language {
    // Small learned word-association culture, not semantic understanding.
    //
    // All persistent data is JSON; all random choices use the world's saved RNG.
    // Internal rehearsal reinforces associations without increasing outside exposure.
    let _COUNT <- 1000000;
    let _DEFAULTS <- {'max_words': 256, 'max_phrases': 64, 'max_links': 768, 'max_sentence_words': 14, 'innovation_chance': 0.12};
    let _CAPS <- {'max_words': 256, 'max_phrases': 64, 'max_links': 768, 'max_sentence_words': 32};
    let _TOKEN <- re.compile("[\\w']+", re.UNICODE);
    fn initial_language() {
      return {'version': 1, 'tokens': {}, 'bigrams': {}, 'phrases': [], 'origins': {}, 'dialect': {}, 'innovations': {}, 'total_heard': 0, 'total_spoken': 0, 'reflections': 0};
    }
    fn _settings(lonk) {
      let raw <- lonk.world.config.get('culture', {});
      let raw <- raw if isinstance(raw, dict) else {};
      let result <- {};
      for (key, default) in _DEFAULTS.items() {
        let value <- raw.get(key, default);
        if type(value) not in (int, float) or not math.isfinite(value) {
          let value <- default;
        }
        let result[key] <- max(0.0, min(1.0, value)) if key == 'innovation_chance' else max(1, min(_CAPS[key], int(value)));
      }
      return result;
    }
    fn _words(message) {
      return [word[:40] for word in _TOKEN.findall(str(message)[:500].lower())][:100];
    }
    fn _bump(table, key) {
      let table[key] <- min(_COUNT, table.get(key, 0) + 1);
    }
    fn _prune(state, settings) {
      let tokens <- state['tokens'];
      while len(tokens) > settings['max_words'] {
        remove tokens[min(tokens, key=tokens.get)];
      }
      for name in ('origins', 'dialect', 'innovations') {
        let state[name] <- {key: value for key, value in state[name].items() if key in tokens};
      }
      let links <- {a: {b: count for b, count in row.items() if b in tokens} for a, row in state['bigrams'].items() if a in tokens};
      let links <- {a: row for a, row in links.items() if row};
      let edges <- [(count, a, b) for a, row in links.items() for b, count in row.items()];
      for (_, a, b) in sorted(edges, key=lambda edge: edge[0])[:max(0, len(edges) - settings['max_links'])] {
        remove links[a][b];
      }
      let state['bigrams'] <- {a: row for a, row in links.items() if row};
      let state['phrases'] <- state['phrases'][-settings['max_phrases']:];
    }
    fn learn(lonk, message, speaker_id='player', internal=false) {
      // Learn words and directed transitions; never trigger another creature.
      let state <- lonk.linguistics;
      let words <- _words(message);
      if not words {
        return;
      }
      let settings <- _settings(lonk);
      let source <- str(speaker_id)[:80];
      for word in words {
        _bump(state['tokens'], word);
        state['origins'].setdefault(word, source);
        if word not in state['dialect'] {
          let state['dialect'][word] <- lonk.world.rng.randint(1, 5);
        }
      }
      for (a, b) in zip(words, words[1:]) {
        _bump(state['bigrams'].setdefault(a, {}), b);
      }
      if not internal {
        let state['total_heard'] <- min(_COUNT, state['total_heard'] + 1);
        let phrase <- ' '.join(words[:settings['max_sentence_words']]);
        if phrase in state['phrases'] {
          state['phrases'].remove(phrase);
        }
        state['phrases'].append(phrase);
      }
      _prune(state, settings);
    }
    fn _choose(rng, weighted) {
      let total <- sum((weight for _, weight in weighted));
      let draw <- rng.randrange(total);
      for (item, weight) in weighted {
        let draw <- draw - weight;
        if draw < 0 {
          return item;
        }
      }
      raise ValueError('Empty language choice');
    }
    fn _innovate(lonk, word) {
      let (state, rng) <- (lonk.linguistics, lonk.world.rng);
      let known <- list(state['tokens']);
      if len(word) < 2 {
        return word;
      }
      let other <- rng.choice(known);
      if other != word and len(other) > 1 {
        let result <- (word[:max(1, len(word) // 2)] + other[len(other) // 2:])[:40];
        let bases <- [word, other];
      }
      else {
        let index <- rng.randrange(len(word));
        let result <- (word[:index] + rng.choice('aeiou') + word[index + 1:])[:40];
        let bases <- [word];
      }
      if result == word or result in state['tokens'] {
        return word;
      }
      let state['innovations'][result] <- bases;
      let state['origins'][result] <- str(lonk.uid)[:80];
      let state['tokens'][result] <- 1;
      let state['dialect'][result] <- 5;
      if word in state['bigrams'] {
        let state['bigrams'][result] <- dict(state['bigrams'][word]);
      }
      return result;
    }
    fn compose(lonk, prompt=null, internal=false) {
      // Recombine learned transitions, with occasional jumps and pronunciation drift.
      //
      // total_spoken counts generated outward utterances; callers should invoke this
      // only when speech is enabled. Explicit scripted speech is counted by callers.
      //
      let (state, rng) <- (lonk.linguistics, lonk.world.rng);
      if not state['tokens'] {
        return null;
      }
      let settings <- _settings(lonk);
      let overlap <- list(dict.fromkeys((w for w in _words(prompt or '') if w in state['tokens'])));
      let candidates <- overlap or list(state['tokens']);
      fn weighted(words) {
        return [(w, max(1, int(math.sqrt(state['tokens'][w]))) * state['dialect'][w]) for w in words];
      }
      let word <- _choose(rng, weighted(candidates));
      let length <- rng.randint(min(3, settings['max_sentence_words']), settings['max_sentence_words']);
      let sentence <- [word];
      for _ in range(length - 1) {
        let row <- state['bigrams'].get(word, {});
        if row and rng.random() < 0.78 {
          let word <- _choose(rng, [(w, count * state['dialect'][w]) for w, count in row.items()]);
        }
        else {
          let word <- _choose(rng, weighted(list(state['tokens'])));
        }
        sentence.append(word);
      }
      if rng.random() < settings['innovation_chance'] {
        let index <- rng.randrange(len(sentence));
        let sentence[index] <- _innovate(lonk, sentence[index]);
      }
      let text <- ' '.join(sentence);
      if text in state['phrases'] or text == ' '.join(_words(prompt or '')) {
        let alternatives <- [w for w in state['tokens'] if w != sentence[-1]];
        if alternatives {
          let sentence[-1] <- _choose(rng, weighted(alternatives));
          let text <- ' '.join(sentence);
        }
      }
      if not internal {
        let state['total_spoken'] <- min(_COUNT, state['total_spoken'] + 1);
      }
      _prune(state, settings);
      return text;
    }
    fn reflect(lonk) {
      let thought <- compose(lonk, internal=true);
      if thought {
        learn(lonk, thought, speaker_id=lonk.uid, internal=true);
        let lonk.linguistics['reflections'] <- min(_COUNT, lonk.linguistics['reflections'] + 1);
      }
      return thought;
    }
    fn inherit(parent, baby) {
      // Copy culture/origins, reset heard/spoken/reflection developmental counters.
      //
      // Association frequencies remain cultural evidence, not the baby's experience.
      // Personal preferences are rerolled so descendants develop their own voice.
      //
      let baby.linguistics <- copy.deepcopy(parent.linguistics);
      for key in ('total_heard', 'total_spoken', 'reflections') {
        let baby.linguistics[key] <- 0;
      }
      let baby.linguistics['dialect'] <- {w: baby.world.rng.randint(1, 5) for w in baby.linguistics['tokens']};
      _prune(baby.linguistics, _settings(baby));
    }
    fn summary(lonk) {
      let state <- lonk.linguistics;
      return f"{len(state['tokens'])} words · {state['total_heard']} heard · {state['reflections']} thoughts · {len(state['innovations'])} inventions";
    }
    fn validate_state(state) {
      // Raise ValueError for malformed/unbounded saved language; return True.
      fn require(condition) {
        if not condition {
          raise ValueError('Invalid learned language state');
        }
      }
      fn token(value) {
        return isinstance(value, str) and 0 < len(value) <= 40 and (_TOKEN.fullmatch(value) is not null);
      }
      fn count(value, low=0, high=_COUNT) {
        return type(value) is int and low <= value <= high;
      }
      require(type(state) is dict and set(state) == set(initial_language()));
      require(type(state['version']) is int and state['version'] == 1);
      for key in ('total_heard', 'total_spoken', 'reflections') {
        require(count(state[key]));
      }
      for key in ('tokens', 'bigrams', 'origins', 'dialect', 'innovations') {
        require(type(state[key]) is dict and len(state[key]) <= 256);
      }
      let tokens <- state['tokens'];
      require(all((token(w) and count(n, 1) for w, n in tokens.items())));
      require(set(state['origins']) == set(tokens) == set(state['dialect']));
      require(all((isinstance(s, str) and len(s) <= 80 for s in state['origins'].values())));
      require(all((count(n, 1, 5) for n in state['dialect'].values())));
      let links <- 0;
      for (word, row) in state['bigrams'].items() {
        require(word in tokens and type(row) is dict and (0 < len(row) <= 256));
        require(all((w in tokens and count(n, 1) for w, n in row.items())));
        let links <- links + len(row);
      }
      require(links <= 768);
      require(type(state['phrases']) is list and len(state['phrases']) <= 64);
      require(all((isinstance(p, str) and 0 < len(p) <= 1311 and (0 < len(p.split()) <= 32) and all((token(w) for w in p.split())) for p in state['phrases'])));
      for (word, bases) in state['innovations'].items() {
        require(word in tokens and type(bases) is list and (1 <= len(bases) <= 2));
        require(all((token(w) for w in bases)));
      }
      return true;
    }
    fn validate(lonk) {
      return validate_state(lonk.linguistics);
    }
  }
}
