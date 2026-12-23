<p align="center">
  <img src="static/images/icons/logo.svg" width="120" alt="Span logo">
</p>

<h1 align="center">Span</h1>

Span is a simple, minimalist focus timer. It doesn't use the pomodoro technique. You choose how long you want to focus, start the timer and get on with it.

<p align="center">
  <img src="static/images/screenshots/timer.png" width="49%" alt="Span counting down, with 42 minutes left">
  <img src="static/images/screenshots/presets.png" width="49%" alt="Span with its three presets above the clock">
</p>

## Features

- Three presets for the times you use most, each with your own label
- An optional notification before the time ends, so you can wrap up your work or studies instead of being cut off
- Background sounds to help with immersion
- Lives in the system tray: closing the window keeps the timer running. If you'd rather have it quit, you can turn it off in preferences.

<p align="center">
  <img src="static/images/screenshots/preferences.png" width="60%" alt="The Preferences dialog">
</p>

## Running it

```bash
git clone https://github.com/young-kaesar/timer.git
cd timer
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/main.py
```

On Windows, activate the environment with `.venv\Scripts\activate` instead.

Run it from the project's root folder, as above: some icons are loaded relative to it.

## Tests

```bash
pytest
```

## Credits

- **Sounds:** a mix of these two Pixabay collections, [alarms](https://pixabay.com/collections/span-alarm-sounds-35118297/) and [backgrounds](https://pixabay.com/collections/span-background-sounds-35118300/), plus [Airplane Cabin Chime](https://freesound.org/people/Qvantor/sounds/879806/) by Qvantor and [Pull out](https://notificationsounds.com/notification-sounds/pull-out-551) by Notification Sounds ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Some were edited to fit the app.
- **Icons:** a mix of the [Entypo](https://www.svgrepo.com/collection/entypo-icons), [Solar Bold](https://www.svgrepo.com/collection/solar-bold-icons) and [Licons Oval Line](https://www.svgrepo.com/collection/licons-oval-line-interface-icons) collections, with small changes.
- **Font:** [Inter](https://github.com/rsms/inter)
