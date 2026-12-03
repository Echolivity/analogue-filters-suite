// df_key.js — Dub Filter v1.6 external key (sidechain) input selector.
//
// The device's key input is plugin~ channels 3/4, which Live exposes as the DeviceIO
// "this_device audio_inputs 0". This script fills two umenus from that DeviceIO and sets it:
//   outlet 0 -> source menu  (routing types:    Ext. In, 1-MIDI, 3-Audio, ..., No Input)
//   outlet 1 -> tap menu     (routing channels: Pre FX, Post FX, Post Mixer, sub-outputs)
// Live stores the routing with the set. Changes made elsewhere (track renamed, track added or
// deleted, routing changed from another device view) are observed and the menus follow.
// Tested in Live 12 / Max 8.6: io.set("routing_type", <type object>) is the working set form.
//
// Messages: bang / init (from live.thisdevice, deferred), type <menu index>, channel <menu index>

autowatch = 0;
inlets = 1;
outlets = 2;
setinletassist(0, "init / type <n> / channel <n>");
setoutletassist(0, "to the source umenu");
setoutletassist(1, "to the tap umenu");

var io = null;
var obs = [];
var types = [];
var chans = [];

function parse(v, key) {
    try { return JSON.parse(String(v))[key]; } catch (e) { return null; }
}

function fill(out, list, cur) {
    outlet(out, "clear");
    var sel = -1;
    for (var i = 0; i < list.length; i++) {
        outlet(out, "append", list[i].display_name);
        if (cur && list[i].identifier === cur.identifier) sel = i;
    }
    if (sel >= 0) outlet(out, "set", sel);
}

function refresh() {
    if (!io || !io.id || io.id == 0) return;
    types = parse(io.get("available_routing_types"), "available_routing_types") || [];
    chans = parse(io.get("available_routing_channels"), "available_routing_channels") || [];
    var t = parse(io.get("routing_type"), "routing_type");
    var c = parse(io.get("routing_channel"), "routing_channel");
    fill(0, types, t);
    // "No Input" has one blank channel: show it as a dash (the set uses the original objects)
    var shown = chans;
    if (chans.length == 1 && chans[0].display_name === "") shown = [{ display_name: "-", identifier: chans[0].identifier }];
    fill(1, shown, c);
}

function changed() { refresh(); }

function init() {
    io = new LiveAPI(null, "this_device audio_inputs 0");
    if (!io || !io.id || io.id == 0) { post("df_key: no external key input on this device\n"); io = null; return; }
    obs = [];
    var props = ["available_routing_types", "available_routing_channels", "routing_type", "routing_channel"];
    for (var i = 0; i < props.length; i++) {
        var o = new LiveAPI(changed, "this_device audio_inputs 0");
        o.property = props[i];
        obs.push(o);
    }
    refresh();
}

function bang() { init(); }

function type(n) {
    if (!io || n < 0 || n >= types.length) return;
    io.set("routing_type", types[n]);
    refresh();
}

function channel(n) {
    if (!io || n < 0 || n >= chans.length) return;
    io.set("routing_channel", chans[n]);
    refresh();
}
