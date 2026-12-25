#kembang nembak skill function
scoreboard objectives add kembang dummy
scoreboard players add @e[type=rex:kembangnembak] kembang 1
execute as @e[type=rex:nembak] at @s run tp @s ^^^2
execute as @e[type=rex:nembak] at @s if entity @e[r=2,type=rex:venustreat] run camerashake add @a[r=50] 0.7 0.3 positional
execute as @e[type=rex:nembak] at @s if entity @e[r=2,type=rex:venustreat] run particle rex:natbeam ~~~
execute as @e[type=rex:nembak] at @s if entity @e[r=2,type=rex:venustreat] run particle rex:natimpas ~~~
execute as @e[type=rex:nembak] at @s if entity @e[r=2,type=rex:venustreat] run particle rex:vinetitikplas ~~~
execute as @e[type=rex:nembak] at @s if entity @e[r=2,type=rex:venustreat] run effect @e[tag=meksa,c=1] instant_health 1 1 true
execute as @e[type=rex:nembak] at @s if entity @e[r=2,type=rex:venustreat] run playsound items.natimp @a[r=50]
execute as @e[type=rex:nembak] at @s if entity @e[r=2,type=rex:venustreat] run particle rex:thornledaksaa
execute as @e[type=rex:nembak] at @s if entity @e[r=2,type=rex:venustreat] run damage @e[r=2,family=!damage,family=!real,type=!item,type=!armor_stand,type=!xp_orb,tag=!meksa] 10 entity_attack entity @e[tag=meksa,c=1]
execute as @e[type=rex:nembak] at @s if entity @e[r=2,type=rex:venustreat] run event entity @s despawn
execute as @e[type=rex:kembangnembak,scores={kembang=20}] at @s run summon rex:nembak ~~~ facing ^^^1000
execute as @e[type=rex:kembangnembak,scores={kembang=20}] at @s run playsound items.natpecu @a[r=50]
execute at @e[type=rex:nembak] run particle rex:thortas ~~~

scoreboard players add @e[type=rex:venustreat] kembang 1
execute as @e[type=rex:venustreat] at @s run tp @e[tag=treat] @s
execute as @e[type=rex:venustreat,scores={kembang=20}] at @s positioned ^10 ^ ^-17.3 run summon rex:kembangnembak ~~~ facing @s
execute as @e[type=rex:venustreat,scores={kembang=30}] at @s positioned ^-20 ^ ^0 run summon rex:kembangnembak ~~~ facing @s
execute as @e[type=rex:venustreat,scores={kembang=40}] at @s positioned ^0 ^ ^20 run summon rex:kembangnembak ~~~ facing @s
execute as @e[type=rex:venustreat,scores={kembang=50}] at @s positioned ^-10 ^ ^-17.3 run summon rex:kembangnembak ~~~ facing @s
execute as @e[type=rex:venustreat,scores={kembang=60}] at @s positioned ^17.3 ^ ^10 run summon rex:kembangnembak ~~~ facing @s
execute as @e[type=rex:venustreat,scores={kembang=70}] at @s positioned ^-17.3 ^ ^10 run summon rex:kembangnembak ~~~ facing @s
execute as @e[type=rex:venustreat,scores={kembang=80}] at @s positioned ^20 ^ ^0 run summon rex:kembangnembak ~~~ facing @s
execute as @e[type=rex:venustreat,scores={kembang=90}] at @s positioned ^0 ^ ^-20 run summon rex:kembangnembak ~~~ facing @s
execute as @e[type=rex:venustreat,scores={kembang=100}] at @s positioned ^-17.3 ^ ^-10 run summon rex:kembangnembak ~~~ facing @s
execute as @e[type=rex:venustreat,scores={kembang=110}] at @s positioned ^10 ^ ^17.3 run summon rex:kembangnembak ~~~ facing @s
execute as @e[type=rex:venustreat,scores={kembang=120}] at @s positioned ^-10 ^ ^17.3 run summon rex:kembangnembak ~~~ facing @s
execute as @e[type=rex:venustreat,scores={kembang=130}] at @s positioned ^17.3 ^ ^-10 run summon rex:kembangnembak ~~~ facing @s
execute as @e[type=rex:venustreat,scores={kembang=150}] at @s run summon rex:kembanginti ~~35~

#kembanginti skill function
scoreboard objectives add kembanginti dummy
scoreboard players add @e[type=rex:kembanginti] kembanginti 1
execute as @e[type=rex:kembanginti,scores={kembanginti=20}] at @s run particle rex:naturebeam ~~-49~
execute as @e[type=rex:kembanginti,scores={kembanginti=60}] at @e[type=rex:venus] run damage @e[r=25,family=!damage,family=!real,type=!item,type=!armor_stand,type=!xp_orb,tag=!meksa] 20 entity_attack entity @e[tag=meksa,c=1]
execute as @e[type=rex:kembanginti,scores={kembanginti=70}] at @e[type=rex:venus] run damage @e[r=25,family=!damage,family=!real,type=!item,type=!armor_stand,type=!xp_orb,tag=!meksa] 20 entity_attack entity @e[tag=meksa,c=1]
execute as @e[type=rex:kembanginti,scores={kembanginti=80}] at @e[type=rex:venus] run damage @e[r=25,family=!damage,family=!real,type=!item,type=!armor_stand,type=!xp_orb,tag=!meksa] 20 entity_attack entity @e[tag=meksa,c=1]
execute as @e[type=rex:kembanginti,scores={kembanginti=80}] at @e[type=rex:venus] run particle rex:vinetitikplastika
execute as @e[type=rex:kembanginti,scores={kembanginti=80}] at @e[type=rex:venus] run particle rex:natafter
execute as @e[type=rex:kembanginti,scores={kembanginti=81}] at @s run event entity @e[type=rex:venus,c=1] despawn
execute as @e[type=rex:kembanginti,scores={kembanginti=81}] at @s run event entity @e[type=rex:venustreat,c=1] despawn
execute as @e[type=rex:kembanginti,scores={kembanginti=84}] at @s run event entity @s despawn