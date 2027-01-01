# Apple TV for eisy

![Apple TV](apple-tv.png)

Let your house follow the TV: start a movie and the lights dim, pause it and they come back up. See whether each Apple TV is on, the app and what is playing, and turn it on or off, play or pause, using only your own network with no Apple account.

- Artist, album and time details show only in Apple apps; other apps may show less.
- Pairing takes two codes per Apple TV.
- The first install takes a few minutes, because one part is built on your eisy. Wait for it to finish; the plugin starts by itself.
- Direct alerts to UD Mobile and by voice on Alexa (needs the Alexa Devices plugin): new tvOS version, Apple TV not reachable, not paired.

7-day free trial.

FULLY COMPATIBLE WITH NEW EISY PLUGINS.

## IMPORTANT: Apple apps only for some values

**Type, Artist, Minutes In, Length and Album show ONLY with Apple apps, such as Apple TV and Music.**

**With other apps, such as YouTube TV, expect them to be Unknown, None or 0.** The app decides what it reports. There is no setting that changes this.

## IMPORTANT: pairing takes TWO codes
Each Apple TV shows **two different codes**, one after the other. **You are not done after the first one.** Send both.

## First time

1. Install the plugin. The first install takes a few minutes, because one part is built on your eisy. Wait for it to finish; the plugin starts by itself. Then open it. After about 30 seconds the Configuration page lists each Apple TV found as **Show (name)**, set to **no**.
2. Set **yes** for the ones you want and save.
3. On the Apple TV node press **Pair (2 codes)**.
4. Type **Code 1 of 2** from the TV and press **Send Code**.
5. Wait for **Waiting For Code 2 of 2**, then send the **new** code the same way.

## What you see

With any app:

- **Status**: On, Off, Not Paired, Waiting For Code 1 of 2, Number Sent, Waiting For Code 2 of 2, or Not Reachable
- **Playing**: Nothing, Playing, Paused, Loading, Seeking or Stopped
- **App**: the app that is playing
- **Title**: the show, movie or song, when the app gives one
- **Channel or Artist**: some apps show a channel name here (YouTube TV does)

**Only with Apple apps (Apple TV, Music):**

- **Type**: Video, Music or TV
- **Artist** (in Channel or Artist): the singer or band
- **Minutes In** and **Length**
- **Album**: for music

| Value | Apple Music app | Apple TV app | Other apps |
|---|---|---|---|
| Type | **Yes** | **Yes** | Usually Unknown |
| Artist | **Yes** | Usually None | Sometimes a channel name |
| Minutes In and Length | **Yes** | **Yes** | Usually nothing, 0 for live TV |
| Album | **Yes** | None | None |

Live TV apps report the length of the whole stream, many hours, not of the show, so anything over 6 hours is shown as **0**. There is nothing to set up for the names: each one is added when it is first seen.

## Buttons

Turn On, Turn Off, Play or Pause, Volume Up, Volume Down, Pair (2 codes), Send Code.

Volume Up and Volume Down may do nothing when the Apple remote controls a receiver, soundbar or TV by infrared, for example with Dolby audio sent to a receiver. There is no volume number and no mute.

The Apple TV controller also has a **Restart Plugin** button. It restarts this plugin only, and a program can press it.

## Programs

- **When the TV turns on:** If: the Apple TV Status is On.
- **Dim the lights for a movie:** If: Playing is Playing. Then: dim your lights. **With the Apple TV app only**, you can add And Type is Video.
- **Paused:** If: Playing is Paused. Then: raise the lights.

Use **Status**, **Playing** and **App** in programs with any app. **Type, Minutes In and Length work in programs ONLY with Apple apps.** An app can be picked once the Apple TV has used it. The Title, Channel and Album lists hold the last 100 names and reuse the oldest, so they are for reading and are not reliable in programs. **Minutes In** updates about once a minute.

## Phone alerts (UD Mobile)

Supports direct UD Mobile alerts, with no program to write: an Apple TV that got a new tvOS version, an Apple TV not reachable for 10 minutes, and an Apple TV that is not paired. Off until you turn them on.

1. On your phone, install the UD Mobile app, sign in to this eisy and allow notifications.
2. In this plugin's Configuration, add a custom parameter named `phone_alerts` with the value `yes`, and Save.
3. Optional: to alert one UD Mobile group only, add `alert_group` with the group's name exactly as UD Mobile shows it.
4. Optional: add `alert_skip` with the alerts you do not want, separated by commas: tvos updated, not reachable, not paired.
5. Reload the eisy page, open the Apple TV controller node and press **Send Test Alert**.

## Alexa alerts

Supports Alexa alerts (requires the Alexa Devices plugin): your Echo or speaker group says the same alerts. Off until you turn them on.

1. Install **Alexa Devices**, version 2.2 or newer (2.1 works with Echo numbers only), from the eisy plugin store, and sign it in to Amazon. Page: https://github.com/macjeff/alexa-devices-eisy Forum: https://forum.universal-devices.com/topic/47873-alexa-devices-21-speaks-for-other-plugins/
2. In this plugin's Configuration, add `alexa_alerts` with the value `yes`, and Save.
3. Choose the Echo (optional): see **Pick which Echo speaks** below. Leave `alexa_device` empty and every Echo speaks.
4. Optional: `alexa_message` for your own wording, with {what} where the alert goes. Start it with `[announce]` for a chime.
5. Press **Send Test Alert**. The Echo says it within a few seconds.

- **alexa_device**: which Echo or speaker group speaks. Leave it empty and every Echo speaks. To use one, type its **name** (for example `Kitchen`) or its **number** (for example `5`). Capitals, spaces and apostrophes do not matter: `Jeffs office` finds Jeff's office. Names need Alexa Devices 2.2 or newer. See "Pick which Echo speaks" below for how to find the name and the number.

### Pick which Echo speaks

By default every Echo speaks. To use just one:

1. In eisy-ui, open the **Alexa Devices** plugin and click its **Announcements** node.
2. Press **Set Target**. The list shows every Echo and speaker group with its number, like **Kitchen (5)** or **Jeffs office (11)**. Do not choose one; just read it and close the list.
3. Open this plugin's **Configuration** page, add the setting **alexa_device**, and type the name (`Kitchen`) or the number (`5`). Press **Save**.
4. Press **Send Test Alert** on this plugin's controller node and listen. The Echo you picked should speak.

Good to know:
- A name or a number both work. Names are easier to read; numbers are shorter.
- If two Echos have similar names, type the whole name. A name that fits two Echos is refused, and the log says so.
- If the name matches no Echo, nothing is spoken and the log says "no Echo called ...". Check the spelling against the Set Target list.
- Speaker groups work too, so one group can reach many Echos.
- If you ever delete and reinstall Alexa Devices, names keep working, but numbers might change. Check the Set Target list again.
- To pick the Echo for one message only, start `alexa_message` with `[device Kitchen]` or `[device 5]`. Start it with `[announce]` for the announcement chime. You can use both: `[device Kitchen] [announce] Heads up. {what}`.

`alert_skip` applies to both. Alerts are checked once a minute, starting a few minutes after the plugin starts. They are extra notice only.

## Daily report

For one message a day with each Apple TV's status and tvOS version, add the setting `report_time` with a time such as `7:00 AM` or `07:00`, and Save. It goes to UD Mobile if `phone_alerts` is yes and is spoken if `alexa_alerts` is yes. Optional: `report_group` sends it to another UD Mobile group than `alert_group`. Without `report_time` there is no report. To try it now, press **Send Test Alert** on the controller node; it sends the report too. If the plugin was not running at that time, the report waits for the next day.

## Plugin notices

The messages this plugin shows on its own page about a problem (a failed sign-in, a lost connection and the like) can also alert you. Each is a separate setting, off until you add it: add a custom parameter named `Alert on plugin problem to UD Mobile` with the value `yes`, and/or one named `Alert on plugin problem to Alexa` with the value `yes`, then Save. Optional: `notice_group` sends the UD Mobile ones to another group than `alert_group`. Each problem is sent once, when it first appears. Alexa speaks on the Echo or speaker group set in `alexa_device` (empty or 0 is All Devices) and needs the Alexa Devices plugin.

## tvOS version

Each Apple TV node shows **tvOS Version**, the version the TV reports. Apple does not publish whether an update is waiting, so the plugin cannot tell; it tells you when the version **changes** (the tvOS updated alert).

## Privacy

Everything stays on your network. The pairing keys are kept in the plugin's private folder on this system.

## Thanks

Built on [pyatv](https://github.com/postlund/pyatv) by Pierre Ståhl and contributors (MIT license). Two small fixes for tvOS 27, proposed to that project, are applied by the plugin.

Apple TV is a trademark of Apple Inc. This plugin is not made or approved by Apple.

## Version notes

**1.0.3** Installs on eisys that lack the C development files (the install used to fail with "Install incomplete"). Nothing is compiled any more: the one compiled part of pyatv (miniaudio, used only to play audio files, which this plugin never does) is replaced by a small stand-in.

**1.0.2** The first install builds a library on your eisy and takes a few minutes. If the plugin starts before that is done, it now shows a notice, waits, and starts by itself, instead of failing with a missing-module error. If the library cannot be installed, the notice says so and what to do.

**1.0.1** The Echo for Alexa alerts can be chosen by its name (for example Kitchen) or its number; names need Alexa Devices 2.2 or newer. The Alexa instructions are rewritten step by step.

**1.0.0** First release.
