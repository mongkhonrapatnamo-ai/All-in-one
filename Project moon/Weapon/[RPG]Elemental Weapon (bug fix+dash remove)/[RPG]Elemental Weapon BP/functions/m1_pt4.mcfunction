#m1 part4

#Greton M1 - M4

#m1 greton
scoreboard objectives add gretonm1 dummy
scoreboard players add @a[scores={gretonm1=1..}] gretonm1 1
execute as @a[scores={gretonm1=2}] run tag @s add gretonm1
execute as @a[scores={gretonm1=6}] at @s run scriptevent rex:maju1

#greton m1 hitbox and damage
execute as @a[scores={gretonm1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={gretonm1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={gretonm1=8}] at @s run scoreboard players set @s multiplier 150
execute as @a[scores={gretonm1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={gretonm1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={gretonm1=9}] at @s run scriptevent solo:damage
execute as @a[scores={gretonm1=9}] at @s run playsound items.zdevslash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gretonm1=9}] at @s run playsound items.zdevslash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gretonm1=9}] at @s run particle rex:gretpix
execute as @a[scores={gretonm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!gretonm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretonm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!gretonm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretonm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!gretonm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretonm1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={gretonm1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={gretonm1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={gretonm1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={gretonm1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={gretonm1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={gretonm1=25}] run tag @s remove gretonm1
scoreboard players reset @a[scores={gretonm1=26..}] gretonm1

#m2 greton
scoreboard objectives add gretonm2 dummy
scoreboard players add @a[scores={gretonm2=1..}] gretonm2 1
execute as @a[scores={gretonm2=2}] run tag @s add gretonm2
execute as @a[scores={gretonm2=6}] at @s run scriptevent rex:maju1

#greton m2 hitbox and damage
execute as @a[scores={gretonm2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={gretonm2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={gretonm2=8}] at @s run scoreboard players set @s multiplier 150
execute as @a[scores={gretonm2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={gretonm2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={gretonm2=9}] at @s run scriptevent solo:damage
execute as @a[scores={gretonm2=9}] at @s run playsound items.zdevslash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gretonm2=9}] at @s run playsound items.zdevslash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gretonm2=9}] at @s run particle rex:gretledd
execute as @a[scores={gretonm2=9}] at @s run tag @s add gretono
execute as @a[scores={gretonm2=9}] at @s run damage @e[r=5,tag=!gretono,type=!item,type=!armor_stand,type=!xp_orb] 8 entity_attack entity @s
execute as @a[scores={gretonm2=9}] at @s run tag @s remove gretono
execute as @a[scores={gretonm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!gretonm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretonm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!gretonm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretonm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!gretonm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretonm2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={gretonm2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={gretonm2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={gretonm2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={gretonm2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={gretonm2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={gretonm2=25}] run tag @s remove gretonm2
scoreboard players reset @a[scores={gretonm2=26..}] gretonm2

#m3 greton
scoreboard objectives add gretonm3 dummy
scoreboard players add @a[scores={gretonm3=1..}] gretonm3 1
execute as @a[scores={gretonm3=2}] run tag @s add gretonm3
execute as @a[scores={gretonm3=6}] at @s run scriptevent rex:maju2

#greton m3 hitbox and damage
execute as @a[scores={gretonm3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={gretonm3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={gretonm3=8}] at @s run scoreboard players set @s multiplier 150
execute as @a[scores={gretonm3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={gretonm3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={gretonm3=9}] at @s run scriptevent solo:damage
execute as @a[scores={gretonm3=9}] at @s run playsound items.zdevslash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gretonm3=9}] at @s run playsound items.zdevslash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gretonm3=9}] at @s run particle rex:gretledd
execute as @a[scores={gretonm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!gretonm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretonm3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!gretonm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretonm3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!gretonm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretonm3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={gretonm3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={gretonm3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={gretonm3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={gretonm3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={gretonm3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={gretonm3=25}] run tag @s remove gretonm3
scoreboard players reset @a[scores={gretonm3=26..}] gretonm3

#m4 greton
scoreboard objectives add gretonm4 dummy
scoreboard players add @a[scores={gretonm4=1..}] gretonm4 1
execute as @a[scores={gretonm4=2}] run tag @s add gretonm4
execute as @a[scores={gretonm4=6}] at @s run scriptevent rex:maju3

#greton m4 hitbox and damage
execute as @a[scores={gretonm4=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={gretonm4=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={gretonm4=8}] at @s run scoreboard players set @s multiplier 150
execute as @a[scores={gretonm4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={gretonm4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={gretonm4=9}] at @s run scriptevent solo:damage
execute as @a[scores={gretonm4=9}] at @s run scriptevent kb:gretm3
execute as @a[scores={gretonm4=9}] at @s run playsound items.zdevslash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gretonm4=9}] at @s run playsound items.zdevslash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gretonm4=9}] at @s run camerashake add @s 0.5 0.5 positional
execute as @a[scores={gretonm4=9}] at @s run particle rex:gretpix
execute as @a[scores={gretonm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!gretonm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretonm4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!gretonm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretonm4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!gretonm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretonm4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={gretonm4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={gretonm4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={gretonm4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={gretonm4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={gretonm4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={gretonm4=25}] run tag @s remove gretonm4
scoreboard players reset @a[scores={gretonm4=26..}] gretonm4

#Shado M1 - M4

#m1 shado
scoreboard objectives add shadom1 dummy
scoreboard players add @a[scores={shadom1=1..}] shadom1 1
execute as @a[scores={shadom1=2}] run tag @s add shadom1
execute as @a[scores={shadom1=6}] at @s run scriptevent rex:maju1

#shado m1 hitbox and damage
execute as @a[scores={shadom1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={shadom1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={shadom1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={shadom1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={shadom1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={shadom1=9}] at @s run scriptevent solo:damage
execute as @a[scores={shadom1=9}] at @s run playsound items.shadoslash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={shadom1=9}] at @s run particle rex:crowright
execute as @a[scores={shadom1=9}] at @s run particle rex:shadon
execute as @a[scores={shadom1=9}] at @s run particle rex:shadopix
execute as @a[scores={shadom1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!shadom1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:shado_hit
execute as @a[scores={shadom1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!shadom1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:shado_hit
execute as @a[scores={shadom1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!shadom1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:shado_hit
execute as @a[scores={shadom1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={shadom1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={shadom1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={shadom1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={shadom1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={shadom1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={shadom1=25}] run tag @s remove shadom1
scoreboard players reset @a[scores={shadom1=26..}] shadom1

#m2 shado
scoreboard objectives add shadom2 dummy
scoreboard players add @a[scores={shadom2=1..}] shadom2 1
execute as @a[scores={shadom2=2}] run tag @s add shadom2
execute as @a[scores={shadom2=6}] at @s run scriptevent rex:maju1

#shado m2 hitbox and damage
execute as @a[scores={shadom2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={shadom2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={shadom2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={shadom2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={shadom2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={shadom2=9}] at @s run scriptevent solo:damage
execute as @a[scores={shadom2=9}] at @s run playsound items.shadoslash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={shadom2=9}] at @s run particle rex:crowleft
execute as @a[scores={shadom2=9}] at @s run particle rex:shadon
execute as @a[scores={shadom2=9}] at @s run particle rex:shadopix
execute as @a[scores={shadom2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!shadom2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:shado_hit
execute as @a[scores={shadom2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!shadom2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:shado_hit
execute as @a[scores={shadom2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!shadom2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:shado_hit
execute as @a[scores={shadom2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={shadom2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={shadom2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={shadom2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={shadom2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={shadom2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={shadom2=25}] run tag @s remove shadom2
scoreboard players reset @a[scores={shadom2=26..}] shadom2

#m3 shado
scoreboard objectives add shadom3 dummy
scoreboard players add @a[scores={shadom3=1..}] shadom3 1
execute as @a[scores={shadom3=2}] run tag @s add shadom3
execute as @a[scores={shadom3=6}] at @s run scriptevent no:upforward3

#shado m3 hitbox and damage
execute as @a[scores={shadom3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={shadom3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={shadom3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={shadom3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={shadom3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={shadom3=9}] at @s run scriptevent solo:damage
execute as @a[scores={shadom3=9}] at @s run playsound items.shadoslash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={shadom3=9}] at @s run particle rex:shadon
execute as @a[scores={shadom3=9}] at @s run particle rex:shadopix
execute as @a[scores={shadom3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!shadom3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:shado_hit
execute as @a[scores={shadom3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!shadom3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:shado_hit
execute as @a[scores={shadom3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!shadom3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:shado_hit
execute as @a[scores={shadom3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={shadom3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={shadom3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={shadom3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={shadom3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={shadom3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={shadom3=25}] run tag @s remove shadom3
scoreboard players reset @a[scores={shadom3=26..}] shadom3

#m4 shado
scoreboard objectives add shadom4 dummy
scoreboard players add @a[scores={shadom4=1..}] shadom4 1
execute as @a[scores={shadom4=2}] run tag @s add shadom4
execute as @a[scores={shadom4=6}] at @s run scriptevent no:forward6

#shado m4 hitbox and damage
execute as @a[scores={shadom4=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={shadom4=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={shadom4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={shadom4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={shadom4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={shadom4=9}] at @s run playsound items.shadoslash4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={shadom4=9}] at @s run scriptevent solo:damage
execute as @a[scores={shadom4=9}] at @s run particle rex:shadopix
execute as @a[scores={shadom4=9}] at @s run particle rex:shadon
execute as @a[scores={shadom4=9}] at @s run particle rex:crowled
execute as @a[scores={shadom4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!shadom4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:shado_hit
execute as @a[scores={shadom4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!shadom4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:shado_hit
execute as @a[scores={shadom4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!shadom4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:shado_hit
execute as @a[scores={shadom4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={shadom4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={shadom4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={shadom4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={shadom4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={shadom4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={shadom4=25}] run tag @s remove shadom4
scoreboard players reset @a[scores={shadom4=26..}] shadom4

#thorn M1 - M4

#m1 thorn
scoreboard objectives add thornm1 dummy
scoreboard players add @a[scores={thornm1=1..}] thornm1 1
execute as @a[scores={thornm1=2}] run tag @s add thornm1
execute as @a[scores={thornm1=6}] at @s run scriptevent rex:maju1

#thorn m1 hitbox and damage
execute as @a[scores={thornm1=8}] at @s run scoreboard players set @s radius 35
execute as @a[scores={thornm1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={thornm1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={thornm1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={thornm1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={thornm1=9}] at @s run scriptevent solo:damage
execute as @a[scores={thornm1=9}] at @s run playsound items.impsemua @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={thornm1=9}] at @s run playsound items.cambuk @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={thornm1=9}] at @s run particle rex:thornledaka
execute as @a[scores={thornm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=4,tag=!thornm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=3,tag=!thornm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!thornm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!thornm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={thornm1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={thornm1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={thornm1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={thornm1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={thornm1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={thornm1=25}] run tag @s remove thornm1
scoreboard players reset @a[scores={thornm1=26..}] thornm1

#m2 thorn
scoreboard objectives add thornm2 dummy
scoreboard players add @a[scores={thornm2=1..}] thornm2 1
execute as @a[scores={thornm2=2}] run tag @s add thornm2
execute as @a[scores={thornm2=6}] at @s run scriptevent rex:maju1

#thorn m2 hitbox and damage
execute as @a[scores={thornm2=8}] at @s run scoreboard players set @s radius 35
execute as @a[scores={thornm2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={thornm2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={thornm2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={thornm2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={thornm2=9}] at @s run scriptevent solo:damage
execute as @a[scores={thornm2=9}] at @s run playsound items.impsemua @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={thornm2=9}] at @s run playsound items.cambuk @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={thornm2=9}] at @s run particle rex:thornledaka
execute as @a[scores={thornm2=9}] at @s run tag @s add thorno
execute as @a[scores={thornm2=9}] at @s run damage @e[r=5,tag=!thorno,type=!item,type=!armor_stand,type=!xp_orb] 8 entity_attack entity @s
execute as @a[scores={thornm2=9}] at @s run tag @s remove thorno
execute as @a[scores={thornm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=4,tag=!thornm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=3,tag=!thornm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!thornm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!thornm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={thornm2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={thornm2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={thornm2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={thornm2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={thornm2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={thornm2=25}] run tag @s remove thornm2
scoreboard players reset @a[scores={thornm2=26..}] thornm2

#m3 thorn
scoreboard objectives add thornm3 dummy
scoreboard players add @a[scores={thornm3=1..}] thornm3 1
execute as @a[scores={thornm3=2}] run tag @s add thornm3
execute as @a[scores={thornm3=8}] at @s run scriptevent rex:maju1

#thorn m3 hitbox and damage
execute as @a[scores={thornm3=8}] at @s run scoreboard players set @s radius 35
execute as @a[scores={thornm3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={thornm3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={thornm3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={thornm3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={thornm3=9}] at @s run scriptevent solo:damage
execute as @a[scores={thornm3=9}] at @s run playsound items.basicaw @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={thornm3=9}] at @s run playsound items.cambuk @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={thornm3=9}] at @s run particle rex:thornledaka
execute as @a[scores={thornm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=4,tag=!thornm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=3,tag=!thornm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!thornm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!thornm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={thornm3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={thornm3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={thornm3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={thornm3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={thornm3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={thornm3=25}] run tag @s remove thornm3
scoreboard players reset @a[scores={thornm3=26..}] thornm3

#m4 thorn
scoreboard objectives add thornm4 dummy
scoreboard players add @a[scores={thornm4=1..}] thornm4 1
execute as @a[scores={thornm4=2}] run tag @s add thornm4
execute as @a[scores={thornm4=8}] at @s run scriptevent rex:maju1

#thorn m4 hitbox and damage
execute as @a[scores={thornm4=8}] at @s run scoreboard players set @s radius 35
execute as @a[scores={thornm4=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={thornm4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={thornm4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={thornm4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={thornm4=9}] at @s run scriptevent solo:damage
execute as @a[scores={thornm4=9}] at @s run playsound items.cambuk @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={thornm4=9}] at @s run particle rex:thornledaka
execute as @a[scores={thornm4=9}] at @s run camerashake add @s 0.5 0.5 positional
execute as @a[scores={thornm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=4,tag=!thornm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=3,tag=!thornm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!thornm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!thornm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:hithorni
execute as @a[scores={thornm4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={thornm4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={thornm4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={thornm4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={thornm4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={thornm4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={thornm4=25}] run tag @s remove thornm4
scoreboard players reset @a[scores={thornm4=26..}] thornm4

#Sakura M1 - M4

#m1 sakura
scoreboard objectives add sakuram1 dummy
scoreboard players add @a[scores={sakuram1=1..}] sakuram1 1
execute as @a[scores={sakuram1=2}] run tag @s add sakuram1
execute as @a[scores={sakuram1=6}] at @s run scriptevent rex:maju1

#sakura m1 hitbox and damage
execute as @a[scores={sakuram1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={sakuram1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={sakuram1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={sakuram1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={sakuram1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={sakuram1=9}] at @s run scriptevent solo:damage
execute as @a[scores={sakuram1=9}] at @s run playsound items.gravity_slash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={sakuram1=9}] at @s run particle rex:grav_slash
execute as @a[scores={sakuram1=9}] at @s run playanimation @s animation.sakura.attack1
execute as @a[scores={sakuram1=9}] at @s run scriptevent no:forward1
execute as @a[scores={sakuram1=9}] at @s run particle rex:sakurap
execute as @a[scores={sakuram1=9}] at @s run tag @s add sakurao
execute as @a[scores={sakuram1=9}] at @s run damage @e[r=5,tag=!sakurao,type=!item,type=!armor_stand,type=!xp_orb] 8 entity_attack entity @s
execute as @a[scores={sakuram1=9}] at @s run tag @s remove sakurao
execute as @a[scores={sakuram1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!sakuram1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={sakuram1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!sakuram1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={sakuram1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!sakuram1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={sakuram1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={sakuram1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={sakuram1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={sakuram1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={sakuram1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={sakuram1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={sakuram1=25}] run tag @s remove sakuram1
scoreboard players reset @a[scores={sakuram1=26..}] sakuram1

#m2 sakura
scoreboard objectives add sakuram2 dummy
scoreboard players add @a[scores={sakuram2=1..}] sakuram2 1
execute as @a[scores={sakuram2=2}] run tag @s add sakuram2

#sakura m2 hitbox and damage
execute as @a[scores={sakuram2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={sakuram2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={sakuram2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={sakuram2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={sakuram2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={sakuram2=9}] at @s run scriptevent solo:damage
execute as @a[scores={sakuram2=9}] at @s run scriptevent hp:restore_small
execute as @a[scores={sakuram2=9}] at @s run playsound items.gravity_slash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={sakuram2=9}] at @s run particle rex:grav_attack
execute as @a[scores={sakuram2=9}] at @s run playanimation @s animation.sakura.attack2
execute as @a[scores={sakuram2=9}] at @s run scriptevent no:forward1
execute as @a[scores={sakuram2=9}] at @s run particle rex:sakurap
execute as @a[scores={sakuram2=9}] at @s run tag @s add sakurao
execute as @a[scores={sakuram2=9}] at @s run damage @e[r=5,tag=!sakurao,type=!item,type=!armor_stand,type=!xp_orb] 8 entity_attack entity @s
execute as @a[scores={sakuram2=9}] at @s run tag @s remove sakurao
execute as @a[scores={sakuram2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!sakuram2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={sakuram2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!sakuram2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={sakuram2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!sakuram2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={sakuram2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={sakuram2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={sakuram2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={sakuram2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={sakuram2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={sakuram2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={sakuram2=25}] run tag @s remove sakuram2
scoreboard players reset @a[scores={sakuram2=26..}] sakuram2

#m3 sakura
scoreboard objectives add sakuram3 dummy
scoreboard players add @a[scores={sakuram3=1..}] sakuram3 1
execute as @a[scores={sakuram3=2}] run tag @s add sakuram3
execute as @a[scores={sakuram3=8}] at @s run scriptevent rex:maju1

#sakura m3 hitbox and damage
execute as @a[scores={sakuram3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={sakuram3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={sakuram3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={sakuram3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={sakuram3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={sakuram3=9}] at @s run scriptevent solo:damage
execute as @a[scores={sakuram3=9}] at @s run scriptevent hp:restore_small
execute as @a[scores={sakuram3=9}] at @s run playsound items.gravity_slash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={sakuram3=9}] at @s run particle rex:grav_attack
execute as @a[scores={sakuram3=9}] at @s run playanimation @s animation.sakura.attack3
execute as @a[scores={sakuram3=9}] at @s run scriptevent no:forward1
execute as @a[scores={sakuram3=9}] at @s run particle rex:sakurap
execute as @a[scores={sakuram3=9}] at @s run tag @s add sakurao
execute as @a[scores={sakuram3=9}] at @s run damage @e[r=4,tag=!sakurao,type=!item,type=!armor_stand,type=!xp_orb] 8 entity_attack entity @s
execute as @a[scores={sakuram3=9}] at @s run tag @s remove sakurao
execute as @a[scores={sakuram3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!sakuram3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={sakuram3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!sakuram3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={sakuram3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!sakuram3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={sakuram3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={sakuram3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={sakuram3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={sakuram3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={sakuram3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={sakuram3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={sakuram3=25}] run tag @s remove sakuram3
scoreboard players reset @a[scores={sakuram3=26..}] sakuram3

#m4 sakura
scoreboard objectives add sakuram4 dummy
scoreboard players add @a[scores={sakuram4=1..}] sakuram4 1
execute as @a[scores={sakuram4=2}] run tag @s add sakuram4
execute as @a[scores={sakuram4=8}] at @s run scriptevent rex:maju1

#sakura m4 hitbox and damage
execute as @a[scores={sakuram4=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={sakuram4=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={sakuram4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={sakuram4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={sakuram4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={sakuram4=9}] at @s run scriptevent solo:damage
execute as @a[scores={sakuram4=9}] at @s run scriptevent hp:restore_small
execute as @a[scores={sakuram4=9}] at @s run playsound items.gravity_slash4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={sakuram4=9}] at @s run particle rex:grav_attack
execute as @a[scores={sakuram4=9}] at @s run playanimation @s animation.sakura.attack4
execute as @a[scores={sakuram4=9}] at @s run scriptevent no:forward3
execute as @a[scores={sakuram4=9}] at @s run camerashake add @s 0.5 0.5 positional
execute as @a[scores={sakuram4=9}] at @s run particle rex:sakurap
execute as @a[scores={sakuram4=9}] at @s run tag @s add sakurao
execute as @a[scores={sakuram4=9}] at @s run damage @e[r=5,tag=!sakurao,type=!item,type=!armor_stand,type=!xp_orb] 8 entity_attack entity @s
execute as @a[scores={sakuram4=9}] at @s run tag @s remove sakurao
execute as @a[scores={sakuram4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!sakuram4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={sakuram4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!sakuram4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={sakuram4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!sakuram4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={sakuram4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={sakuram4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={sakuram4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={sakuram4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={sakuram4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={sakuram4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={sakuram4=25}] run tag @s remove sakuram4
scoreboard players reset @a[scores={sakuram4=26..}] sakuram4


