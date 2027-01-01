import xembra_menu as menu

def check():
    for width in (32, 52, 80):
        all_pages = menu.display('/all', width=width)
        assert max(map(len,all_pages.splitlines())) <= width
        for i, title in enumerate(menu.PAGES,1):
            page = menu.display('/'+str(i),width=width)
            assert page in all_pages or page.split('/ Menu')[0].strip() in all_pages
            assert page.count('/ Menu')==1
            assert not any(t.upper() in page for t in menu.PAGES if t!=title)
    assert '/dreamwhy' in menu.display('/find dream')
    assert '/conflicts' in menu.display('/comflicts')
    assert menu.display('/help all')==menu.display('/all')
    for cmd in ['bye','hello','/wiki bird','/math 42/6','/forget Pip','/reflect deeper','/chat on','/auto off','/xc reflect','/sleep','/paste']:
        assert menu.display(cmd) is None, cmd

if __name__ == '__main__':
    check()
