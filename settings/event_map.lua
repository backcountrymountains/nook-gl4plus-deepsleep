-- Nook Glowlight 4 Plus (bnrv1300) — KOReader key remapping
--
-- KOReader loads this file during Input:init() via the built-in custom event
-- map mechanism (frontend/device/input.lua ~line 293), before any key events
-- are processed. It is the correct device-specific isolation path for
-- remapping keycodes without patching KOReader source.
--
-- PHYSICAL BUTTONS → ANDROID KEYCODES (set by Generic.kl, see README):
--   Top button    scan 191/192 → BACK  (AKEYCODE_BACK  = 4)
--   Bottom button scan 193/194 → MENU  (AKEYCODE_MENU  = 82)
--
-- Both BACK and MENU are hardcoded wake keys in Android's PhoneWindowManager,
-- so they can wake the device from AllWinner deep sleep. (VOLUME_DOWN, the
-- factory mapping for the bottom button, is not a wake key and is silently
-- dropped when mWakefulness=Asleep.)
--
-- REMAPPING INTO LPgFwd / LPgBack:
--   KOReader's input pipeline has two rotation-aware mechanisms that operate
--   on keys named "LPgFwd" and "LPgBack":
--     1. rotation_map: automatically swaps LPgFwd↔LPgBack when the screen
--        is rotated 180° (DEVICE_ROTATED_UPSIDE_DOWN), so the physically-
--        lower button always pages forward regardless of orientation.
--     2. Device:invertButtons(): honours the user's "invert page turn
--        buttons" setting in KOReader's reader menu.
--   Both mechanisms are invisible to "Back" and "Menu" events. Remapping
--   here puts both physical buttons into the LPgFwd/LPgBack family so all
--   of this works correctly.
--
-- NOTE: remapping BACK (keycode 4) → LPgBack means the top button no longer
-- acts as Android's Back key (directory-up, dialog-dismiss, etc.) inside
-- KOReader. On this device the buttons are dedicated page-turn keys; touch
-- and swipe gestures are used for GUI navigation instead.

return {
    [82] = "LPgFwd",  -- MENU  → forward page turn
    [4]  = "LPgBack", -- BACK  → backward page turn
}
