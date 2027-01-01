from xembra_duet import scene_detail
from xembra_shared_scene import fresh

def check():
    s = fresh()
    s.update(place='garden',mode='choose',inventory=['lantern','gear'])
    for answer in ('Garden or mill?', 'Stay in garden.', 'Shallow hole now. Stay in garden.',
                   'Should we go toward the mill or keep watching the river?',
                   'From the greenhouse, should we go to the garden or return to the mill?'):
        assert scene_detail(answer,s)==''
    assert scene_detail('The lantern shines. Garden or mill?',s)=='The lantern shines.'
    s.update(mode='fork',choice=['bridge','orchard'])
    assert scene_detail('The gear is still warm. Should we test it? Stay in garden.',s)=='The gear is still warm.'
    assert not scene_detail('The mill is creaking.',s)
    print('Route checks passed')

if __name__=='__main__':
    check()
