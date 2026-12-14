-- A standalone, screen-space EarthNG status banner.
-- This widget owns its own ImGui window and does not depend on location, roads or navigation.
local M = {}

function M.draw(im)
  if not im or not im.GetMainViewport or not im.SetNextWindowPos or not im.Begin then return end
  local viewport = im.GetMainViewport()
  if not viewport or not viewport.Size or viewport.Size.x <= 0 then return end

  local flags = im.WindowFlags_NoDecoration + im.WindowFlags_NoInputs + im.WindowFlags_NoNav
    + im.WindowFlags_NoSavedSettings + im.WindowFlags_NoFocusOnAppearing
    + im.WindowFlags_NoBringToFrontOnFocus + im.WindowFlags_AlwaysAutoResize
    + im.WindowFlags_NoDocking

  im.SetNextWindowPos(
    im.ImVec2(viewport.Pos.x + viewport.Size.x * 0.5, viewport.Pos.y + 12),
    im.Cond_Always,
    im.ImVec2(0.5, 0)
  )
  im.PushStyleColor2(im.Col_WindowBg, im.ImVec4(0.025, 0.045, 0.035, 0.92))
  im.PushStyleColor2(im.Col_Border, im.ImVec4(0.2, 0.85, 0.4, 1))
  im.PushStyleVar1(im.StyleVar_WindowRounding, 6)
  im.PushStyleVar2(im.StyleVar_WindowPadding, im.ImVec2(12, 7))

  im.Begin('EarthNG update test##standaloneBanner', nil, flags)
  im.TextColored(im.ImVec4(0.35, 1, 0.55, 1), 'EARTHNG TEST: UPDATE OK')
  im.End()

  im.PopStyleVar(2)
  im.PopStyleColor(2)
end

return M
