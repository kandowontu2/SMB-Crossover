"""Replay through natural Game Over, title return and a fourth Mario card."""
from unittest.mock import patch
import sys
import audit_lives_respawn_native_1215 as base


def controller(raw):
    lua = original(raw)
    start = lua.index(' ready(function()return frame>=70')
    stop = lua.index(' while true do coroutine.yield()',start)
    nav = lua[start:stop]
    lua = lua[:stop]+''' while visibleGameOver<8 do coroutine.yield() end
 entered=false;pad=0
 ready(function()return r(0x771)==0 and r(0x773)==3 and r(0x7307)==0 end)
 frames(20)
''' + nav + lua[stop:]
    lua = lua.replace('return frame>=70 and','return frame>=70 and r(0x771)==0 and')
    lua = lua.replace('visibleGameOver>=8','visibleGameOver==8')
    lua = lua.replace("   finish(true,'Three naturally lost Mario lives, published portraits/names and visible Game Over');return",
                      "   assert(stages[3].counter==0)")
    lua = lua.replace(' local ok,why=coroutine.resume(task)', ''' if #stages==4 and stages[4].Main_returns>=4 then
  assert(#lives==4 and lives[4].lives_counter==2 and lives[4].name_matches and lives[4].visible_sprites>0)
  finish(true,'Title restart reached fourth card and gameplay');return
 end
 local ok,why=coroutine.resume(task)''')
    return lua.replace('frame<4000','frame<5200').replace("error('Natural menu timeout')",
        "error('Natural menu timeout '..table.concat({frame,r(0x771),r(0x773),r(0x73f),r(0x7307),r(0x6004),r(0x775)},'/'))")


original = base.controller
if __name__=='__main__':
    with patch.object(base,'controller',controller),patch.object(sys,'argv',[__file__,'--component','study_card_schedule_1215']):
        base.main()
