// Syvantra Skin Changer — CounterStrikeSharp plugin
//
// Applies a Premium player's chosen weapon skins on THIS server only
// (server-side econ item override, same mechanism many community servers
// already use for "free skins" perks — no client file modification, no
// VAC risk). Queries the Syvantra backend's /skins/loadout/{steamId}/
// endpoint (see backend/apps/skins) on player spawn.
//
// HONESTY NOTE: this was written against CounterStrikeSharp's public API
// shape from documentation/memory, not compiled or run against a live
// CS2 server in this session — there is no CounterStrikeSharp/CS2 dev
// environment available where this code was written. The plugin
// lifecycle (BasePlugin, RegisterEventHandler<EventPlayerSpawn>,
// CCSPlayerController, Server.NextFrame) is standard and should be
// correct; the exact schema/property path used in ApplySkinToWeapon for
// setting a weapon's paint kit is the part most likely to need
// adjustment for your specific CounterStrikeSharp version — verify
// against that project's current docs/samples, or consider the
// community "WeaponPaints" plugin (a well-known existing CounterStrikeSharp
// skin-changer) as a reference implementation or drop-in alternative if
// this needs more than a small fix to compile/work on your build.

using System.Net.Http;
using System.Net.Http.Json;
using System.Text.Json;
using System.Text.Json.Serialization;
using CounterStrikeSharp.API;
using CounterStrikeSharp.API.Core;
using CounterStrikeSharp.API.Modules.Utils;

namespace SyvantraSkinChanger;

public class SyvantraSkinChangerConfig : BasePluginConfig
{
    [JsonPropertyName("ApiBaseUrl")]
    public string ApiBaseUrl { get; set; } = "http://localhost:8000/api/v1";

    [JsonPropertyName("ApiKey")]
    public string ApiKey { get; set; } = "";
}

public class SkinSelectionDto
{
    [JsonPropertyName("weaponClassname")]
    public string WeaponClassname { get; set; } = "";

    [JsonPropertyName("paintKitId")]
    public int PaintKitId { get; set; }

    [JsonPropertyName("skinName")]
    public string SkinName { get; set; } = "";
}

public class LoadoutResponseDto
{
    [JsonPropertyName("isPremium")]
    public bool IsPremium { get; set; }

    [JsonPropertyName("selections")]
    public List<SkinSelectionDto> Selections { get; set; } = new();
}

public class SyvantraSkinChangerPlugin : BasePlugin, IPluginConfig<SyvantraSkinChangerConfig>
{
    public override string ModuleName => "Syvantra Skin Changer";
    public override string ModuleVersion => "1.0.0";
    public override string ModuleAuthor => "Syvantra";

    public SyvantraSkinChangerConfig Config { get; set; } = new();
    private readonly HttpClient _http = new();

    public void OnConfigParsed(SyvantraSkinChangerConfig config)
    {
        Config = config;
    }

    public override void Load(bool hotReload)
    {
        RegisterEventHandler<EventPlayerSpawn>(OnPlayerSpawn);
    }

    private HookResult OnPlayerSpawn(EventPlayerSpawn @event, GameEventInfo info)
    {
        var player = @event.Userid;
        if (player == null || !player.IsValid || player.IsBot)
            return HookResult.Continue;

        _ = ApplyLoadoutAsync(player);
        return HookResult.Continue;
    }

    private async Task ApplyLoadoutAsync(CCSPlayerController player)
    {
        if (string.IsNullOrEmpty(Config.ApiKey))
            return; // not configured — fail quiet, matches the backend's own "unconfigured -> 501" honesty pattern

        var steamId = player.SteamID.ToString();
        LoadoutResponseDto? loadout;
        try
        {
            using var request = new HttpRequestMessage(
                HttpMethod.Get, $"{Config.ApiBaseUrl}/skins/loadout/{steamId}/");
            request.Headers.Add("X-Skin-Api-Key", Config.ApiKey);

            using var response = await _http.SendAsync(request);
            if (!response.IsSuccessStatusCode)
                return;

            loadout = await response.Content.ReadFromJsonAsync<LoadoutResponseDto>();
        }
        catch (Exception ex)
        {
            Server.PrintToConsole($"[SyvantraSkinChanger] loadout fetch failed for {steamId}: {ex.Message}");
            return;
        }

        if (loadout == null || !loadout.IsPremium || loadout.Selections.Count == 0)
            return;

        // Apply back on the game's main thread — the HTTP call above runs
        // off-thread, and CS2 entity mutation must happen on-tick.
        Server.NextFrame(() =>
        {
            if (!player.IsValid) return;
            foreach (var selection in loadout.Selections)
            {
                ApplySkinToWeapon(player, selection.WeaponClassname, selection.PaintKitId);
            }
        });
    }

    private void ApplySkinToWeapon(CCSPlayerController player, string weaponClassname, int paintKitId)
    {
        var weaponServices = player.PlayerPawn?.Value?.WeaponServices;
        if (weaponServices == null)
            return;

        foreach (var weaponHandle in weaponServices.MyWeapons)
        {
            var weapon = weaponHandle.Value;
            if (weapon == null || weapon.DesignerName != weaponClassname)
                continue;

            // This is the part flagged in the file header as most likely
            // needing adjustment: the exact attribute-manager property
            // path for setting a paint kit varies across CounterStrikeSharp
            // releases. `FallbackPaintKit` on the weapon's econ item view
            // is the commonly-referenced approach as of recent versions.
            var econItem = weapon.AttributeManager?.Item;
            if (econItem == null)
                continue;

            econItem.FallbackPaintKit = paintKitId;
            Utilities.SetStateChanged(weapon, "CEconEntity", "m_AttributeManager");
        }
    }
}
