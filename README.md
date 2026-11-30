# Tapo TPAP for Home Assistant

Some TP-Link Tapo plugs stop working with Home Assistant's TP-Link integration after a firmware update. The newer firmware logs clients in with a method TP-Link calls TPAP, and the built-in integration (it uses python-kasa) can't speak it yet. Turning on Third-Party Compatibility in the Tapo app is supposed to switch the plug back to the old login. For some people it does. For my P115 it never did, no matter how many times I toggled it or unplugged the plug.

This integration talks to the plug on your local network with Mihai Dinculescu's [tapo](https://github.com/mihai-dinculescu/tapo) library, which supports TPAP. Nothing goes through TP-Link's cloud. I tested that by blocking the plug from the internet in my router and rebooting it: Home Assistant still logged in and turned it off and on. You do need the internet once to pair the plug in the Tapo app, and again whenever you change your TP-Link password, since the plug gets the new one from TP-Link.

## Do you have this problem?

Probably, if the plug is stuck on "Retrying setup" in the TP-Link integration and the log says something like:

```
Device 192.168.1.50 (SMART.TAPOPLUG) uses unsupported encryption type TPAP, enabling third-party compatibility in the official app may help
```

You can check from any computer that has Python:

```
pipx run --spec python-kasa kasa --host 192.168.1.50 discover raw
```

If the output has `"encrypt_type":"TPAP"` and `"tpap_preferred":true`, this is your issue. On my plug, forcing the old login method gets `403 to handshake1`.

## What I tried first

I spent a while on this before writing any code. None of these fixed it for me, but one of them might for you:

- Toggling Third-Party Compatibility off and back on (Me > Third-Party Services in the Tapo app), then unplugging the plug for a few seconds. It still asked for TPAP afterwards.
- Changing my TP-Link password. My old one had symbols in it, and TP-Link's forum has a known issue where passwords with characters like `$ ? %` break third-party logins. Change it anyway if yours has symbols, since other integrations trip over that too. It just didn't change the login method.
- Moving the plug to a different Wi-Fi network. An earlier plug of mine only started working in Home Assistant after I moved it to my other network, and I never figured out why. Keep in mind the P115 only joins 2.4 GHz networks with WPA2. A 5 GHz-only or WPA3-only network won't work at all.

## Install

With HACS: add `https://github.com/epaul6/ha-tapo-tpap` as a custom repository (category Integration), install Tapo TPAP, and restart Home Assistant.

Without HACS: copy `custom_components/tapo_tpap` into your config's `custom_components` folder and restart.

## Setup

Go to Settings > Devices & services > Add integration and pick Tapo TPAP. It asks for three things:

- The plug's IP address. Give the plug a reserved address in your router so it doesn't move.
- The email of the TP-Link account the plug is paired with in the Tapo app.
- That account's password.

If you change your TP-Link password later, every plug logs out. Home Assistant will ask you to log in again on the integration's card. If the plug's IP address changes, use Reconfigure on the integration.

A wrong password stops the integration and asks you to log in again instead of retrying. The plug counts failed logins and will lock you out for a while if there are too many.

## What you get

Each plug shows up as a device with an on/off switch. P110 and P115 plugs also get power in watts and today's energy in kWh, which you can add to the Energy dashboard. There's also a Wi-Fi signal sensor, turned off by default. Everything updates every 15 seconds.

## Which plugs work

I've tested one plug: a P115 (US), hardware 1.26, firmware 1.4.3 Build 251223 Rel.100616.

The P100, P105, P110 and P110M use the same code path and should work too, but I haven't tried them. Power strips, bulbs, cameras and hubs aren't supported. If you try another model, open an issue with the model and firmware version and whether it worked.

## When you won't need this anymore

python-kasa is working on TPAP support ([issue #1590](https://github.com/python-kasa/python-kasa/issues/1590)). Once a Home Assistant release includes it, delete the plug from this integration and add it back with the regular TP-Link integration.

## License

MIT. The plug communication is all done by the [tapo](https://github.com/mihai-dinculescu/tapo) library.
