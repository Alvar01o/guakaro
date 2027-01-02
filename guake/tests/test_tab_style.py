from types import SimpleNamespace

from guake.tab_style import CSS
from guake.tab_style import TabStyle


def make_settings(wanted):
    state = {"modern-tabs": wanted}
    callbacks = []
    general = SimpleNamespace(
        get_boolean=lambda key: state[key],
        onChangedValue=lambda key, callback: callbacks.append(callback),
    )
    return SimpleNamespace(general=general), state, callbacks


def test_the_style_follows_the_setting():
    settings, state, callbacks = make_settings(True)
    style = TabStyle(settings)
    assert style.applied
    state["modern-tabs"] = False
    callbacks[0]("modern-tabs")
    assert not style.applied
    state["modern-tabs"] = True
    callbacks[0]("modern-tabs")
    assert style.applied


def test_it_does_not_apply_a_style_that_is_turned_off():
    settings, _, _ = make_settings(False)
    assert not TabStyle(settings).applied


def test_the_style_only_reaches_the_tabs_of_the_terminals():
    # Any other notebook, such as the one of the preferences, keeps the look of the theme
    selectors = [line for line in CSS.decode().splitlines() if line.startswith(("#", "."))]
    assert selectors
    assert all(selector.startswith("#notebook-teminals") for selector in selectors)


def test_no_background_lets_the_desktop_through():
    # The window has an alpha channel: a translucent background would be almost invisible over it
    # and the bars would look transparent. Lines of 1 px over the bar are fine.
    from guake import context_watcher

    for css in (CSS, context_watcher.CSS):
        for line in css.decode().splitlines():
            if "background" in line:
                assert "rgba(" not in line, line
