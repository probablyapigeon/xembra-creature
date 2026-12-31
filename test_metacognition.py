from xembra_language import Conversation


def check():
    c = Conversation(':memory:')
    m = c.mind
    def say(q):
        return c.reply(q, {}, 'calm', None)
    try:
        assert 'No recorded' in say('/thinking')
        say('I saw a beautiful little bird today.')
        turn = m.turns
        assert 'focus bird' in say('What are you thinking about?')
        why = say('Why are you thinking about that?')
        assert 'scored bird' in why and 'novelty' in why
        m.dynamics.reflect('idle')
        assert say('/whythisthought') == why
        assert 'template' in say('What do you think about that thought?')
        assert 'cycles' in say('/reflect deeper')
        assert 'rules' in say('/reflect deeper')
        assert 'limit' in say('/reflect deeper')
        assert m.turns == turn
        for _ in range(12):
            say('/reflect')
        assert len(m.meta.history) == 10
        for q in ['A bird can fly','A fish cannot fly','Pip is a bird','Pip is a fish']:
            say(q)
        assert 'Unresolved' in say('/conflicts pip')
        assert 'conflicts' in say('Can Pip fly?')
        assert 'Open question' in say('/uncertainty')
        say('Pip cannot fly')
        assert 'Exception' in say('/conflicts pip')
        assert 'No,' in say('Can Pip fly?')
        say('Kit is a bird')
        assert 'Yes,' in say('Can Kit fly?')
        assert 'inference' in say('/uncertainty')
        say('/forget pip')
        assert 'No recorded' in say('/thinking')
    finally:
        c.concepts.db.close()
    print('Metacognition checks passed')


if __name__ == '__main__':
    check()
