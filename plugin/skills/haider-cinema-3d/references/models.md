# Real models by meaning (Poly Haven, scanned textures, CC0: free for commercial work, no credit needed)

`K.model('id',size=.9)` downloads and places it (needs the network to polyhaven.com; if it is blocked, use `objects.py` or a .glb the user sends). List checked on 24 December 2026: 522 models. Full list with sizes and tags: `curl -s 'https://api.polyhaven.com/assets?type=models' -A haider-cinema-3d`. **`models.jpg` next to this file shows every model of this table: open it before choosing.** Look at one still before you build a scene on a model.

| Meaning | id |
|---|---|
| filming, content | `vintage_video_camera` `Camera_01` `filmstrip_projector_8mm` `projector_screen` |
| announcing, spreading | `Megaphone_01` `boombox` `portable_searchlight` |
| idea | `lightbulb_01` `lightbulb_led` `industrial_pipe_lamp` |
| calling, message, support | `korean_public_payphone_01` `postcard_set_01` `vintage_radio_transceiver` |
| money, selling, shop | `CashRegister_01` `treasure_chest` `CoffeeCart_01` `cardboard_box_01` |
| time, deadline | `alarm_clock_01` `wall_clock` `vintage_pocket_watch` `digital_wrist_watch` `mantel_clock_01` |
| work, office | `clipboard` `classic_laptop` (1990s; a modern one: `objects.laptop`) `stationery_supplies` `office_notepads` `binder_notebook` `vintage_stapler` `metal_office_desk` `desk_lamp_arm_01` |
| searching, detail | `magnifying_glass_01` `binoculars` `vintage_microscope` `metal_detector` |
| plan, strategy, winning | `chess_set` `dartboard` `seadogs_compass` `football` (old, worn) |
| making, repairing | `Drill_01` `cross_pein_hammer` `metal_toolbox` `adjustable_wrench` `measuring_tape_01` `screwdriver` `hand_plane_no4` `spinning_wheel_01` |
| playing, fun | `gamepad` `gaming_console` `rubber_duck_toy` `Ukulele_01` |
| watching, media | `Television_01` `television_02` `cassette_player` |
| safety, warning | `lifebuoy` `life_jacket` `fire_alarm` `WetFloorSign_01` `security_camera_01` `medical_box` |
| traps, risk | `mousetrap` `cannon_01` `rusted_hacksaw` |
| travel, leaving | `vintage_suitcase` `ship_pinnace` `street_lamp_01` |
| sea, life | `bronze_whale_statue` `bronze_ray_statue` `bronze_shark_statue` (use as jelly forms) `lambis_shell` `rock_07` `rock_09` |
| sitting, absence, comfort | `mid_century_lounge_chair` `BarberShopChair_01` `ArmChair_01` `modern_arm_chair_01` `Sofa_01` |
| home, heritage | `Lantern_01` `brass_diya_lantern` `brass_goblets` `tea_set_01` `chinese_tea_table` `ornate_mirror_01` `throw_pillows_01` `dining_table` |
| food | `croissant` `strawberry_chocolate_cake` `carrot_cake` `lemon` |
| power, energy | `portable_generator` `power_box_01` `circuit_board` |
| cleaning up, trash | `metal_trash_can` `trashbag` `wooden_broom` |
| exams, school | `SchoolDesk_01` `standing_chalkboard_01` `book_encyclopedia_set_01` `round_spectacles` |

Weapons in the list are left out on purpose. Models with several parts (stationery, toolbox) come in as separate objects: hide the parts you do not need with `hide_render`. Some lie flat (wrist watch, spectacles, clipboard): stand them up with `rot=(math.radians(80),0,0)` and look at a still.

Built in code, no download (`objects.py`): `phone` `laptop` `mouse` `impeller` `podium` `plate` (engraved name) `word` (solid 3D Arabic in chrome, gold, titanium, black) `sheet` (paper).

Skies and textures from the same source (CC0): `pictures.poly('hdri','belfast_sunset_puresky','8k')` is the sea film's sunset (65 MB, sun at .602 of the width); others that looked good: `qwantani_sunset_puresky`, `table_mountain_1_puresky`, `the_sky_is_on_fire`. Textures used: `sand_03`, `walnut_veneer`.
