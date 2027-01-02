def toggle_guake_by_dbus():
    # pylint: disable=import-outside-toplevel
    from guake.macos import IS_MACOS

    if IS_MACOS:
        from guake.macos import dbus
    else:
        import dbus

    try:
        bus = dbus.SessionBus()
        remote_object = bus.get_object("org.guakaro.RemoteControl", "/org/guakaro/RemoteControl")
        print("Sending 'toggle' message to Guakaro")
        remote_object.show_hide()
    except dbus.DBusException:
        pass
