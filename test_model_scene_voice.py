from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock
import time
from xembra_bridge import Bridge
from xembra_language import Conversation
from xembra_speech import play


def check():
    with TemporaryDirectory() as folder:
        def create(name):
            root=Path(folder)/name
            root.mkdir()
            side=Bridge(root,Conversation(root/'test.db'),None,None)
            side.show=lambda text:None
            side.c.enabled=True
            return side
        a,b=create('Dawn'),create('Dusk')
        try:
            a.command('/talk Explore the river')
            with patch('xembra_duet.complete',return_value='The quiet pulse of stillness and silence.') as model:
                for turn in range(1,13):
                    side=b if turn%2 else a
                    with side.db:
                        side.db.execute('UPDATE exchange SET due=?',(time.time()-.1,))
                    for _ in range(100):
                        side.next_poll=0
                        side.poll()
                        if side.duet.job is None:
                            break
                        time.sleep(.01)
                    report=a.command('/duet')
                    assert f'turn {turn} | Qwen + native scene' in report, report
                    assert 'no location yet' not in report and 'pulse of stillness' not in report
                    assert side.duet.scene['story']==turn
                    assert side.duet.scene['place'] in b.command('/duet')
                    if turn==1:
                        assert 'Fiction | river' in report
                assert model.call_count==12
        finally:
            for side in (a,b):
                side.close()
                side.c.concepts.db.close()
    busy=Exception('busy')
    busy.excepinfo=(0,None,None,None,0,-2147201018)
    voice=Mock()
    voice.Speak.side_effect=[busy,None]
    play('test',lambda: voice)
    assert voice.Speak.call_count==2
    print('Model scene and device retry passed')

if __name__=='__main__':
    check()
