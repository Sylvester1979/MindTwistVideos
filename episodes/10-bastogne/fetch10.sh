#!/bin/bash
# ep10: rebuild the whole workspace in an empty Higgsfield sandbox (its files disappear 24 h after the last use).
#   git clone -b ep10-bastogne https://github.com/Sylvester1979/mindtwistvideos /home/user/mt
#   bash fetch10.sh          every input, md5 checked (images: Leonardo CDN; voice, clips, sfx: Higgsfield library)
# then: prep10.py -> edit_voice10.py (needs the two whisper files, see the end) -> timeline10.py -> fx10/maps10 -> render10.py
ROOT=${MT_ROOT:-/home/user/ep10}; HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p $ROOT/{voice,audio,sfx,music,clips,src,plates,map,fonts,archive,chunks,test,img}; cd $ROOT
B=https://d2ol7oe51mr4n9.cloudfront.net/user_3L2lvQVLX6rgy8yPCpaPMg1GJlx
UA="MindTwistGR/1.0 (documentary production)"
get() { # file md5-prefix url
  [ -s "$1" ] || curl -sfL -g -A "$UA" -m 100 -o "$1" "$3" || { echo "FAIL $1"; return; }
  [ "$2" = - ] || case $(md5sum < "$1") in $2*) ;; *) echo "MD5 $1";; esac; }
get voice/voice_v12_raw.mp3 58baa4fd $B/99f29579-8a7d-4630-a7bc-3897d29b4022.mp3
get sfx/vinyl_rewind_eba6dbf8.mp3 8162ce3a $B/1d6ace4f-b9fa-40f8-89b2-081c6a4e57fd.mp3
get sfx/typewriter_a3694023.mp3 e54ee97b $B/ed944951-a203-4891-be83-ab696178a7f9.mp3
get sfx/wind_189cbb4b.mp3 e2e3a658 $B/37bf896e-1475-4811-a487-985bc0b7bf50.mp3
get sfx/war_0dd8d7a6.mp3 d6ad6b91 $B/ebd0ac70-c8a9-4cc3-9fc0-4f51dc10e5b0.mp3
get music/music.wav 412ba4cf $B/d1d61594-5673-42d3-b50c-a20336a3e0a9.mp3   # Suno «Winter Siege» (a WAV, whatever the extension says)
get clips/clip1_s04_wan3_720p.mp4 2b939d19 $B/1889cd74-6be3-41ab-ba65-a67ed2af6179.mp4
get clips/clip2_s35_renee.mp4 47f20f66 $B/cceba9ff-b6c7-442b-8782-4863e7ebe1a6.mp4
get clips/clip3_s41_sherman.mp4 e246d051 $B/97260ff0-993c-424a-8ff3-2adf193ff556.mp4
G=https://raw.githubusercontent.com/google/fonts/main
get fonts/EBGaramond.ttf - "$G/ofl/ebgaramond/EBGaramond%5Bwght%5D.ttf"
get fonts/SpecialElite.ttf - "$G/apache/specialelite/SpecialElite-Regular.ttf"
get fonts/Caveat.ttf - "$G/ofl/caveat/Caveat%5Bwght%5D.ttf"
get fonts/SignDIN.ttf - "$G/ofl/barlowsemicondensed/BarlowSemiCondensed-Bold.ttf"
mkdir -p thumb; get thumb/T1.jpg - "https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fd8cb-1746-64c0-ac3f-23983ba2fef2/google/gemini-nano-banana-3_Draw_a_vertical_graphic-novel_cover_about_the_siege_of_Bastogne_December_1944_wi-0.jpg"
get archive/a03.jpg - "https://catalog.archives.gov/medialz/presidential-libraries/truman/photographs/63/63-518.jpg"
W=https://commons.wikimedia.org/wiki/Special:FilePath
get archive/a38.jpg - "$W/Ren%C3%A9e%20Lemaire%20%281914-1944%29.jpg"
get archive/a46.png - "$W/Nuts-christmas-message.png"
get archive/a32.jpg - "$W/McAuliffeBastogneChristmasLetter101Airborne.jpg"
while read -r k m u; do get img/$k.jpg $m "$u"; done <<'LIST'
S01 4c3fbbd1 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc58c-076a-6a80-a53c-0900b8ce137f/google/gemini-nano-banana-3_Draw_the_snowbound_edge_of_the_American_lines_outside_a_besieged_town_in_the_Bel-0.jpg
S02 a1cadd20 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fbf5b-1b5f-6f90-900b-062c4006918f/google/gemini-nano-banana-3_Draw_four_German_soldiers_crossing_a_snowfield_under_a_white_flag_Belgian_Ardenn-0.jpg
S05 43c07db1 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fbf5b-52e0-6f50-9c7f-e862c607e8b6/google/gemini-nano-banana-3_Draw_a_German_armoured_attack_pushing_through_the_snowy_forests_of_the_Ardennes_-0.jpg
S07 1e83e9a6 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fbf5b-70b3-63c0-8a95-d705e7bda27d/google/gemini-nano-banana-3_Draw_American_paratroopers_arriving_by_truck_at_night_outside_Bastogne_December_-0.jpg
S08 395c150a https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fbf5b-d84c-63b0-9d94-90a2808abd79/google/gemini-nano-banana-3_Draw_a_freezing_American_paratrooper_in_his_foxhole_Bastogne_December_1944._Use_-0.jpg
S10 6c8c28b2 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fbf5e-fe2b-6f10-8425-19321732a97a/google/gemini-nano-banana-3_Draw_German_soldiers_massing_at_the_edge_of_a_forest_above_Bastogne_December_194-0.jpg
S11 74c760bc https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fbf5f-1536-6610-93c4-6f031012f112/google/gemini-nano-banana-3_Draw_a_field_medical_kit_running_out_of_supplies_in_a_besieged_town_December_194-0.jpg
S12 b47e4b47 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fbf5f-2c98-6b50-b8d2-0effdf41667d/google/gemini-nano-banana-3_Draw_General_McAuliffe_commanding_from_a_cellar_headquarters_in_Bastogne_Decembe-0.jpg
S13 49be8eb0 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fbf5c-47c8-6450-add9-c52830fd1677/google/gemini-nano-banana-3_Draw_the_night_parachute_drop_over_Normandy_June_1944._Use_Image_1_only_for_the_-0.jpg
S14 f91fcb1d https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc58d-d9a8-6910-ad90-a0d490bd4b61/google/gemini-nano-banana-3_Draw_four_German_soldiers_coming_up_a_snowy_road_under_a_white_flag_near_Bastogn-0.jpg
S15 504164c4 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc58e-2b74-6820-9033-04b5cdb65d40/google/gemini-nano-banana-3_Draw_a_German_ultimatum_held_out_in_a_gloved_hand_Bastogne_22_December_1944._Use-0.jpg
S16 acfe754b https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc58e-54bd-65b0-be04-d6e2a9501ae1/google/gemini-nano-banana-3_Draw_American_paratroopers_in_a_foxhole_learning_of_the_German_surrender_demand_-0.jpg
S17 dde2452b https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc58e-8ca4-6e10-bfc8-32997dbceb6b/google/gemini-nano-banana-3_Draw_German_artillery_aimed_at_a_besieged_town_Ardennes_December_1944._Use_Image-0.jpg
S18 a983577e https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc58e-e78e-6ce0-bcf2-597a04a8c244/google/gemini-nano-banana-3_Draw_General_McAuliffe_scoffing_at_the_German_surrender_demand_cellar_headquarte-0.jpg
S20 33df38fa https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc592-76ad-6e00-9071-fe5c832db15b/google/gemini-nano-banana-3_Draw_General_McAuliffe_and_his_staff_deciding_how_to_answer_the_Germans_cellar_h-0.jpg
S21 ad5e5001 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc592-b106-6660-a91c-c897bc6075f3/google/gemini-nano-banana-3_Draw_a_young_staff_officer_suggesting_the_answer_to_General_McAuliffe_cellar_hea-0.jpg
S22 431d7c17 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc592-ce0b-6990-b7af-5936e718eb87/google/gemini-nano-banana-3_Draw_a_field_typewriter_in_a_wartime_cellar_office_Bastogne_22_December_1944._Us-0.jpg
S24 421d43e6 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc595-c282-6620-a65f-f611bc79fb8d/google/gemini-nano-banana-3_Draw_Colonel_Harper_handing_General_McAuliffe_s_reply_to_the_German_major_in_the-0.jpg
S25 d6615979 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc58f-0f0f-61c0-b496-0a26928adb67/google/gemini-nano-banana-3_Draw_Colonel_Harper_an_American_paratroop_regimental_commander_in_the_snow_near_-0.jpg
S27 04b74e60 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc595-fe22-60e0-817d-35b6857bd456/google/gemini-nano-banana-3_Draw_Colonel_Harper_telling_the_German_major_what_the_answer_means_near_Bastogne-0.jpg
S28 1f01007d https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc592-e8d3-6110-b49e-d00c2b2ffc76/google/gemini-nano-banana-3_Draw_American_paratroopers_waiting_in_their_foxholes_after_the_surrender_demand_-0.jpg
S29 cbbb95c4 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc592-fccd-6d00-b233-5781d58883bd/google/gemini-nano-banana-3_Draw_the_same_German_guns_from_Image_2_now_silent_under_falling_snow_Ardennes_De-0.jpg
S30 655e75d7 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc5a8-22b7-6ba0-9aff-f18cc3787977/google/gemini-nano-banana-3_Draw_General_McAuliffe_writing_his_Christmas_message_to_his_men_cellar_headquart-0.jpg
S31 8591b990 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc5a8-4272-6490-b34b-85f2a13b33c5/google/gemini-nano-banana-3_Draw_an_American_paratrooper_reading_the_general_s_Christmas_message_in_a_dugout-0.jpg
S33 bb975fd6 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fd826-a605-6530-8e4a-c1ae739b8916/google/gemini-nano-banana-3_Draw_a_German_night_air_raid_over_Bastogne_Christmas_Eve_1944._Use_Image_1_only_-0.jpg
S34 a96ab4c5 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc5a8-8cd2-6d00-85e3-e4169039f0a5/google/gemini-nano-banana-3_Draw_the_bombed_aid_station_burning_at_night_Bastogne_Christmas_Eve_1944._Use_Im-0.jpg
S36 c9c52980 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fb45a-141b-6830-a12f-0d3f9f842be5/google/gemini-nano-banana-3_Draw_a_character_reference_portrait_of_Ren%C3%A9e_a_Belgian_nurse_in_Bastogne_Decemb-0.jpg
S37 eb2bac8c https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc5a8-f209-6750-9c31-f04140d524c8/google/gemini-nano-banana-3_Draw_a_family_hardware_shop_on_a_snowy_street_in_Bastogne_at_dusk_December_1944.-0.jpg
S39 84ff347f https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc5b2-6fca-60f0-afd3-75aee43f74d2/google/gemini-nano-banana-3_Draw_German_Panzer_IV_tanks_attacking_at_dawn_on_Christmas_Day_outside_Bastogne_-0.jpg
S40 fb1d1e66 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc5f6-fa3b-6b50-8876-a1eb7c23aec8/google/gemini-nano-banana-3_Draw_two_American_paratroopers_next_to_a_destroyed_German_Panzer_IV_tank_burning-0.jpg
S42 8fddd206 https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc5ad-7fce-6f50-85c2-b23cd46bd73f/google/gemini-nano-banana-3_Draw_General_McAuliffe_outdoors_among_his_paratroopers_after_the_siege_Bastogne_-0.jpg
S43 b88eb8bf https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc5ad-9bd8-6b10-b992-be4972a629a5/google/gemini-nano-banana-3_Draw_the_paratroopers_of_Bastogne_standing_up_out_of_their_foxholes_late_Decembe-0.jpg
S45 cc83100d https://cdn.leonardo.ai/users/923390d1-fd63-4fc4-b201-420dad137743/generations/1f1fc606-4345-6fd0-8e9b-0c97bb65a3c5/google/gemini-nano-banana-3_Draw_the_besieged_town_of_Bastogne_at_dawn_after_the_Christmas_bombings_alive_wo-0.jpg
LIST
for f in img/S*.jpg; do k=$(basename $f .jpg); [ src/$k.png -nt $f ] || convert $f src/$k.png; done
for k in A03 A38 A32; do l=$(echo $k | tr A-Z a-z); [ -s src/$k.png ] || convert archive/$l.jpg src/$k.png; done
[ -s src/A46.png ] || convert archive/a46.png src/A46.png
# OpenStreetMap around Bastogne (maps10.py)
if [ ! -s map/osm.json ]; then
  Q='[out:json][timeout:180][bbox:49.86,5.48,50.14,5.96];(way[landuse=forest];way[natural=wood];way[landuse=residential];way[waterway~"^(river|stream)$"];way[railway~"^(rail|disused|abandoned|razed)$"];way[highway~"^(trunk|primary|secondary|tertiary|unclassified)$"];node[place~"^(town|village|hamlet|suburb|locality)$"];);out geom;'
  for H in https://overpass-api.de https://overpass.kumi.systems; do
    curl -sf -A "$UA" -m 200 --data-urlencode "data=$Q" -o map/osm.json $H/api/interpreter && break; done
fi
ls -la map; echo "src: $(ls src | wc -l)  FETCH_DONE"
