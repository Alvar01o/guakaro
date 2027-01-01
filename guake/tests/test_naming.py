from guake.naming import rename
from guake.naming import translate


def test_rename_changes_the_name_but_not_the_commands():
    assert rename("Start Guake at login") == "Start Guakaro at login"
    assert rename("guake-toggle in Guake") == "guake-toggle in Guakaro"
    assert rename("") == ""


def test_translate_renames_but_keeps_the_empty_message():
    gettext = translate(lambda message: f"<{message}>")
    assert gettext("Guake") == "<Guakaro>"
    assert gettext("") == ""
