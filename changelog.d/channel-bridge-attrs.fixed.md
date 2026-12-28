- **``ux_dom.ui.channel_bridge`` passes values on as given.** With ux-channel installed,
  ``trust`` and ``target`` were escaped twice, so the browser read broken arguments. ``host``
  was ignored; now it signs the control, and its errors are raised. The bridge no longer
  imports ux-channel for this, so it does not depend on its old component kit.
