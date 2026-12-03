-- =====================================================================
--  Mini TiagDash -> rusEFI (uaEFI) : launch control arme depuis le dash
--
--  A coller dans TunerStudio : Advanced -> Lua Script, puis "Burn".
--  Reglages rusEFI (Launch Control) :
--    Launch Control          : Enabled
--    Activation Mode         : Lua
--    Launch RPM, Speed Threshold, TPS... : comme d'habitude, c'est le
--    calculateur qui decide, le dash ne fait qu'armer.
--
--  Le dash envoie la trame 0x6A0 toutes les 100 ms :
--    octet 0 = 1 arme / 0 desarme, octet 1 = compteur.
--  Securite : plus de trame pendant 0,5 s (dash eteint, cable debranche)
--  -> launch desarme.
--
--  Fonctions verifiees dans le firmware uaEFI release 2026-08-12
--  (canRxAdd, onCanRx, setTickRate, onTick, Timer, setLaunchTrigger).
--  Verification : la jauge "luaLaunchState" passe a 1 quand le dash est arme.
-- =====================================================================

DASH_LAUNCH_ID = 0x6A0     -- meme valeur que LAUNCH_CAN_ID dans le dash
TIMEOUT_S      = 0.5

armed = false
lost = Timer.new()
lost:reset()

function onCanRx(bus, id, dlc, data)
  if id == DASH_LAUNCH_ID then
    armed = (data[1] == 1)
    lost:reset()
  end
end

canRxAdd(DASH_LAUNCH_ID)
setTickRate(20)

function onTick()
  if lost:getElapsedSeconds() > TIMEOUT_S then
    armed = false
  end
  setLaunchTrigger(armed and 1 or 0)   -- le firmware attend un nombre (1 / 0)
end
