# Syvantra Skin Changer (CounterStrikeSharp plugin)

Applies a Premium Syvantra user's chosen weapon skins on **your own CS2 server only** — a server-side cosmetic override, the same mechanism many community servers already use to offer free skins as a perk. It never touches a player's local game files, so it carries none of the risk a client-side skin changer would.

**Important — read before deploying:** this plugin was written against CounterStrikeSharp's public API shape without a live CS2/CounterStrikeSharp environment to compile or test against. The plugin lifecycle (`BasePlugin`, event registration, `Server.NextFrame`) is standard and should be correct as written. The one part flagged as needing verification is `ApplySkinToWeapon`'s exact schema property path for setting a paint kit — that detail has shifted across CounterStrikeSharp releases. If it doesn't compile or apply correctly on your version, check CounterStrikeSharp's current docs/sample plugins for the current econ-item attribute API, or look at the community "WeaponPaints" plugin (a well-known existing CounterStrikeSharp skin changer) as a reference or drop-in alternative.

## Requirements

- A CS2 dedicated server with [CounterStrikeSharp](https://github.com/roflmuffin/CounterStrikeSharp) (and Metamod:Source, which CounterStrikeSharp itself requires) already installed.
- .NET 8 SDK to build this project.
- Your Syvantra backend reachable from the game server (same machine or LAN is simplest for testing).

## Build

```bash
dotnet build -c Release
```

This produces `SyvantraSkinChanger.dll` under `bin/Release/net8.0/`.

## Install

1. Copy the built DLL to your CS2 server's `game/csgo/addons/counterstrikesharp/plugins/SyvantraSkinChanger/` folder.
2. On first load, CounterStrikeSharp generates a config file at `addons/counterstrikesharp/configs/plugins/SyvantraSkinChanger/SyvantraSkinChanger.json`. Edit it:

```json
{
  "ApiBaseUrl": "http://<your-backend-host>:8000/api/v1",
  "ApiKey": "<same value as SKIN_LOOKUP_API_KEY in backend/.env>"
}
```

3. Restart the server (or use CounterStrikeSharp's plugin reload command).

## How it works

1. A player spawns.
2. The plugin reads their `SteamID` (CounterStrikeSharp already knows this — no extra linking needed on the game-server side).
3. It calls `GET {ApiBaseUrl}/skins/loadout/{steamId}/` with the shared `X-Skin-Api-Key` header.
4. If the account is Premium and has skin selections saved (via the Syvantra desktop app's Skinchanger page), it applies each one to the matching weapon, server-side only.
5. Non-Premium players, or players who haven't linked a Steam ID / picked skins yet, are silently unaffected.
