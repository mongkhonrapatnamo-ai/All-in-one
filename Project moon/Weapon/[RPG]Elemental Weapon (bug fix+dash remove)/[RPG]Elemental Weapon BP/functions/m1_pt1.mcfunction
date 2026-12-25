#m1 general
scoreboard objectives add attack_delay dummy
scoreboard players add @a[scores={attack_delay=..120}] attack_delay 1

#Leaf m1 - m4

#m1 Leaf
scoreboard objectives add leafm1 dummy
scoreboard players add @a[scores={leafm1=1..}] leafm1 1
execute as @a[scores={leafm1=2}] at @s run tag @s add leafm1
execute as @a[scores={leafm1=7}] at @s run scriptevent rex:maju1

#leaf m1 hitbox and damage
execute as @a[scores={leafm1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={leafm1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={leafm1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={leafm1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={leafm1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={leafm1=9}] at @s run scriptevent solo:damage
execute as @a[scores={leafm1=9}] at @s run playsound items.wind_slash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={leafm1=9}] at @s run particle rex:leaf_attack
execute as @a[scores={leafm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!leafm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:leaf_hit
execute as @a[scores={leafm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!leafm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:leaf_hit
execute as @a[scores={leafm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!leafm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:leaf_hit
execute as @a[scores={leafm1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={leafm1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={leafm1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={leafm1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={leafm1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={leafm1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={leafm1=25}] at @s run tag @s remove leafm1
scoreboard players reset @a[scores={leafm1=26..}] leafm1

#m2 leaf
scoreboard objectives add leafm2 dummy
scoreboard players add @a[scores={leafm2=1..}] leafm2 1
execute as @a[scores={leafm2=2}] run tag @s add leafm2
execute as @a[scores={leafm2=6}] at @s run scriptevent rex:maju1

#leaf m2 hitbox and damage
execute as @a[scores={leafm2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={leafm2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={leafm2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={leafm2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={leafm2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={leafm2=9}] at @s run scriptevent solo:damage
execute as @a[scores={leafm2=9}] at @s run playsound items.wind_slash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={leafm2=9}] at @s run particle rex:leaf_attack
execute as @a[scores={leafm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!leafm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:leaf_hit
execute as @a[scores={leafm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!leafm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:leaf_hit
execute as @a[scores={leafm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!leafm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:leaf_hit
execute as @a[scores={leafm2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={leafm2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={leafm2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={leafm2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={leafm2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={leafm2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={leafm2=25}] at @s run tag @s remove leafm2
scoreboard players reset @a[scores={leafm2=26..}] leafm2

#m3 leaf
scoreboard objectives add leafm3 dummy
scoreboard players add @a[scores={leafm3=1..}] leafm3 1
execute as @a[scores={leafm3=2}] run tag @s add leafm3
execute as @a[scores={leafm3=6}] at @s run scriptevent rex:maju1

#m3 leaf hitbox and damage
execute as @a[scores={leafm3=9}] at @s run scoreboard players set @s radius 25
execute as @a[scores={leafm3=9}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={leafm3=9}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={leafm3=9}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={leafm3=9}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={leafm3=10}] at @s run scriptevent solo:damage
execute as @a[scores={leafm3=10}] at @s run playsound items.wind_slash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={leafm3=10}] at @s run particle rex:leaf_attack
execute as @a[scores={leafm3=10}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!leafm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:leaf_hit
execute as @a[scores={leafm3=10}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!leafm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:leaf_hit
execute as @a[scores={leafm3=10}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!leafm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:leaf_hit
execute as @a[scores={leafm3=10}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={leafm3=11}] at @s run scoreboard players reset @s radius
execute as @a[scores={leafm3=11}] at @s run scoreboard players reset @s radpos
execute as @a[scores={leafm3=11}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={leafm3=11}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={leafm3=11}] at @s run scoreboard players reset @s critRate

execute as @a[scores={leafm3=25}] run tag @s remove leafm3
scoreboard players reset @a[scores={leafm3=26..}] leafm3

#m4 leaf
scoreboard objectives add leafm4 dummy
scoreboard players add @a[scores={leafm4=1..}] leafm4 1
execute as @a[scores={leafm4=2}] run tag @s add leafm4
execute as @a[scores={leafm4=6}] at @s run scriptevent rex:mundur2

#leaf m4 hitbox and damage
execute as @a[scores={leafm4=8}] at @s run playsound items.wind_slash4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={leafm4=8}] at @s anchored feet run summon rex:basic ^^1^1 facing ^^^1000
execute as @a[scores={leafm4=8}] at @s run particle rex:leaf_attack
execute as @a[scores={leafm4=8}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!leafm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle lotus:leaf_hit
execute as @a[scores={leafm4=8}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!leafm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle lotus:leaf_hit
execute as @a[scores={leafm4=8}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!leafm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle lotus:leaf_hit
execute as @a[scores={leafm4=8}] at @s run camerashake add @s 1 0.2 positional

execute as @a[scores={leafm4=25}] run tag @s remove leafm4
scoreboard players reset @a[scores={leafm4=26..}] leafm4

#Grav M1 - M4

#m1 grav
scoreboard objectives add gravm1 dummy
scoreboard players add @a[scores={gravm1=1..}] gravm1 1
execute as @a[scores={gravm1=2}] run tag @s add gravm1
execute as @a[scores={gravm1=6}] at @s run scriptevent rex:maju1

#grav m1 hitbox and damage
execute as @a[scores={gravm1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={gravm1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={gravm1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={gravm1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={gravm1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={gravm1=9}] at @s run scriptevent solo:damage
execute as @a[scores={gravm1=9}] at @s run playsound items.gravslash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gravm1=9}] at @s run particle rex:grav_attack
execute as @a[scores={gravm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!gravm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={gravm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!gravm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={gravm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!gravm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={gravm1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={gravm1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={gravm1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={gravm1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={gravm1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={gravm1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={gravm1=25}] run tag @s remove gravm1
scoreboard players reset @a[scores={gravm1=26..}] gravm1

#m2 grav
scoreboard objectives add gravm2 dummy
scoreboard players add @a[scores={gravm2=1..}] gravm2 1
execute as @a[scores={gravm2=2}] run tag @s add grav
execute as @a[scores={gravm2=6}] at @s run scriptevent rex:maju1

#grav m2 hitbox and damage
execute as @a[scores={gravm2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={gravm2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={gravm2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={gravm2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={gravm2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={gravm2=9}] at @s run scriptevent solo:damage
execute as @a[scores={gravm2=9}] at @s run playsound items.gravslash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gravm2=9}] at @s run particle rex:grav_attack
execute as @a[scores={gravm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!gravm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={gravm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!gravm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={gravm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!gravm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={gravm2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={gravm2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={gravm2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={gravm2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={gravm2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={gravm2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={gravm2=25}] run tag @s remove gravm2
scoreboard players reset @a[scores={gravm2=26..}] gravm2

#m3 grav
scoreboard objectives add gravm3 dummy
scoreboard players add @a[scores={gravm3=1..}] gravm3 1
execute as @a[scores={gravm3=2}] run tag @s add gravm3
execute as @a[scores={gravm3=6}] at @s run scriptevent rex:upmaju1

#grav m3 hitbox and damage
execute as @a[scores={gravm3=8}] at @s run scoreboard players set @s radius 50
execute as @a[scores={gravm3=8}] at @s run scoreboard players set @s radpos -1
execute as @a[scores={gravm3=8}] at @s run scoreboard players set @s multiplier 80
execute as @a[scores={gravm3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={gravm3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={gravm3=9}] at @s run scriptevent solo:damage
execute as @a[scores={gravm3=9}] at @s run scriptevent kb:gravityup
execute as @a[scores={gravm3=9}] at @s run playsound items.gravslash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gravm3=9}] at @s run particle rex:impek
execute as @a[scores={gravm3=9}] at @s run particle rex:grav_attack
execute as @a[scores={gravm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!gravm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={gravm3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!gravm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={gravm3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!gravm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={gravm3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={gravm3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={gravm3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={gravm3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={gravm3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={gravm3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={gravm3=25}] run tag @s remove gravm3
scoreboard players reset @a[scores={gravm3=26..}] gravm3

#m4 grav
scoreboard objectives add gravm4 dummy
scoreboard players add @a[scores={gravm4=1..}] gravm4 1
execute as @a[scores={gravm4=2}] run tag @s add gravm4

#grav m4 hitbox and damage
execute as @a[scores={gravm4=8}] at @s run scoreboard players set @s radius 50
execute as @a[scores={gravm4=8}] at @s run scoreboard players set @s radpos -1
execute as @a[scores={gravm4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={gravm4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={gravm4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={gravm4=9}] at @s run scriptevent solo:damage
execute as @a[scores={gravm4=9}] at @s run scriptevent kb:gravitydown
execute as @a[scores={gravm4=9}] at @s run playsound items.gravslash4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gravm4=9}] at @s run particle rex:impek
execute as @a[scores={gravm4=9}] at @s run particle rex:grav_attack
execute as @a[scores={gravm4=9}] at @s run particle rex:gravity2
execute as @a[scores={gravm4=9}] at @s run effect @e[r=6,tag=!gravm4] slowness 3 6 true
execute as @a[scores={gravm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!gravm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={gravm4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!gravm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={gravm4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!gravm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={gravm4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={gravm4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={gravm4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={gravm4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={gravm4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={gravm4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={gravm4=25}] run tag @s remove gravm4
scoreboard players reset @a[scores={gravm4=26..}] gravm4

#Loght M1 - M4

#m1 loght
scoreboard objectives add loghtm1 dummy
scoreboard players add @a[scores={loghtm1=1..}] loghtm1 1
execute as @a[scores={loghtm1=2}] run tag @s add loghtm1
execute as @a[scores={loghtm1=6}] at @s run scriptevent rex:maju1

#loght m1 hitbox and damage
execute as @a[scores={loghtm1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={loghtm1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={loghtm1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={loghtm1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={loghtm1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={loghtm1=9}] at @s run scriptevent solo:damage
execute as @a[scores={loghtm1=9}] at @s run playsound items.loghtslash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={loghtm1=9}] at @s run particle rex:loght_attack
execute as @a[scores={loghtm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!loghtm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={loghtm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!loghtm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={loghtm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!loghtm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={loghtm1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={loghtm1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={loghtm1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={loghtm1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={loghtm1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={loghtm1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={loghtm1=25}] run tag @s remove loghtm1
scoreboard players reset @a[scores={loghtm1=26..}] loghtm1

#m2 loght
scoreboard objectives add loghtm2 dummy
scoreboard players add @a[scores={loghtm2=1..}] loghtm2 1
execute as @a[scores={loghtm2=2}] run tag @s add loghtm2

#loght m2 hitbox and damage
execute as @a[scores={loghtm2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={loghtm2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={loghtm2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={loghtm2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={loghtm2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={loghtm2=9}] at @s run scriptevent solo:damage
execute as @a[scores={loghtm2=9}] at @s run playsound items.loghtslash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={loghtm2=9}] at @s run particle rex:loght_attack
execute as @a[scores={loghtm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!loghtm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={loghtm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!loghtm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={loghtm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!loghtm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={loghtm2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={loghtm2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={loghtm2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={loghtm2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={loghtm2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={loghtm2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={loghtm2=25}] run tag @s remove loghtm2
scoreboard players reset @a[scores={loghtm2=26..}] loghtm2

#m3 loght
scoreboard objectives add loghtm3 dummy
scoreboard players add @a[scores={loghtm3=1..}] loghtm3 1
execute as @a[scores={loghtm3=2}] run tag @s add loghtm3
execute as @a[scores={loghtm3=6}] at @s run scriptevent rex:maju1

#loght m3 hitbox and damage
execute as @a[scores={loghtm3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={loghtm3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={loghtm3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={loghtm3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={loghtm3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={loghtm3=9}] at @s run scriptevent solo:damage
execute as @a[scores={loghtm3=9}] at @s run playsound items.loghtslash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={loghtm3=9}] at @s run particle rex:basic1
execute as @a[scores={loghtm3=9}] at @s run particle rex:loght_attack
execute as @a[scores={loghtm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!loghtm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={loghtm3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!loghtm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={loghtm3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!loghtm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={loghtm3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={loghtm3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={loghtm3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={loghtm3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={loghtm3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={loghtm3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={loghtm3=25}] run tag @s remove loghtm3
scoreboard players reset @a[scores={loghtm3=26..}] loghtm3

#m4 loght
scoreboard objectives add loghtm4 dummy
scoreboard players add @a[scores={loghtm4=1..}] loghtm4 1
execute as @a[scores={loghtm4=2}] run tag @s add loghtm4
execute as @a[scores={loghtm4=6}] at @s run scriptevent rex:mundur2

#loght m4 hitbox and damage
execute as @a[scores={loghtm4=8}] at @s run scoreboard players set @s radius 30
execute as @a[scores={loghtm4=8}] at @s run scoreboard players set @s radpos -10
execute as @a[scores={loghtm4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={loghtm4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={loghtm4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={loghtm4=9}] at @s run scriptevent solo:damage
execute as @a[scores={loghtm4=9}] at @s run playsound items.loghtslash4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={loghtm4=9}] at @s run particle rex:loght_attack
execute as @a[scores={loghtm4=9}] at @s run particle rex:ptlight ~ ~ ~5
execute as @a[scores={loghtm4=9}] at @s run particle rex:ptlight ~ ~ ~-5
execute as @a[scores={loghtm4=9}] at @s run particle rex:ptlight ~5 ~ ~
execute as @a[scores={loghtm4=9}] at @s run particle rex:ptlight ~-5 ~ ~
execute as @a[scores={loghtm4=9}] at @s anchored feet run summon rex:ex ~~~ facing ^^^1000
execute as @a[scores={loghtm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!loghtm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={loghtm4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!loghtm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={loghtm4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!loghtm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={loghtm4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={loghtm4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={loghtm4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={loghtm4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={loghtm4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={loghtm4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={loghtm4=25}] run tag @s remove loghtm4
scoreboard players reset @a[scores={loghtm4=26..}] loghtm4

#Bluf M1 - M4

#m1 bluf
scoreboard objectives add blufm1 dummy
scoreboard players add @a[scores={blufm1=1..}] blufm1 1
execute as @a[scores={blufm1=2}] run tag @s add blufm1
execute as @a[scores={blufm1=6}] at @s run scriptevent rex:maju1

#bluf m1 hitbox and damage
execute as @a[scores={blufm1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={blufm1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={blufm1=8}] at @s run scoreboard players set @s multiplier 60
execute as @a[scores={blufm1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={blufm1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={blufm1=9}] at @s run scriptevent solo:damage
execute as @a[scores={blufm1=9}] at @s run playsound items.blufb1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={blufm1=9}] at @s run particle rex:bluf_attack
execute as @a[scores={blufm1=9}] at @s run particle rex:blupch2
execute as @a[scores={blufm1=3},tag=mode] at @s run summon rex:jembu1 ^^^ facing ^^^1000
execute as @a[scores={blufm1=9},tag=mode] at @s run particle rex:modebasic ^^1^1
execute as @a[scores={blufm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!blufm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic ~~1~
execute as @a[scores={blufm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!blufm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic ~~1~
execute as @a[scores={blufm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!blufm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic ~~1~
execute as @a[scores={blufm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!blufm1,tag=mode,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic1 ~~1~
execute as @a[scores={blufm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!blufm1,tag=mode,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic1 ~~1~
execute as @a[scores={blufm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!blufm1,tag=mode,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic1 ~~1~
execute as @a[scores={blufm1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={blufm1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={blufm1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={blufm1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={blufm1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={blufm1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={blufm1=25}] run tag @s remove blufm1
scoreboard players reset @a[scores={blufm1=26..}] blufm1

#m2 bluf
scoreboard objectives add blufm2 dummy
scoreboard players add @a[scores={blufm2=1..}] blufm2 1
execute as @a[scores={blufm2=2}] run tag @s add blufm2
execute as @a[scores={blufm2=6}] at @s run scriptevent rex:maju1

#bluf m2 hitbox and damage
execute as @a[scores={blufm2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={blufm2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={blufm2=8}] at @s run scoreboard players set @s multiplier 60
execute as @a[scores={blufm2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={blufm2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={blufm2=9}] at @s run scriptevent solo:damage
execute as @a[scores={blufm2=9}] at @s run playsound items.blufb2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={blufm2=9}] at @s run particle rex:bluf_attack
execute as @a[scores={blufm2=9}] at @s run particle rex:blupch2
execute as @a[scores={blufm2=3},tag=mode] at @s run summon rex:jembu2 ^^^ facing ^^^1000
execute as @a[scores={blufm2=9},tag=mode] at @s run particle rex:modebasic ^^1^1
execute as @a[scores={blufm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!blufm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic ~~1~
execute as @a[scores={blufm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!blufm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic ~~1~
execute as @a[scores={blufm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!blufm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic ~~1~
execute as @a[scores={blufm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!blufm2,tag=mode,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic1 ~~1~
execute as @a[scores={blufm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!blufm2,tag=mode,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic1 ~~1~
execute as @a[scores={blufm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!blufm2,tag=mode,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic1 ~~1~
execute as @a[scores={blufm2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={blufm2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={blufm2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={blufm2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={blufm2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={blufm2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={blufm2=25}] run tag @s remove blufm2
scoreboard players reset @a[scores={blufm2=26..}] blufm2

#m3 bluf
scoreboard objectives add blufm3 dummy
scoreboard players add @a[scores={blufm3=1..}] blufm3 1
execute as @a[scores={blufm3=2}] run tag @s add blufm3
execute as @a[scores={blufm3=6}] at @s run scriptevent rex:maju1

#bluf m3 hitbox and damage
execute as @a[scores={blufm3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={blufm3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={blufm3=8}] at @s run scoreboard players set @s multiplier 60
execute as @a[scores={blufm3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={blufm3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={blufm3=9}] at @s run scriptevent solo:damage
execute as @a[scores={blufm3=9}] at @s run scriptevent kb:blufnaik
execute as @a[scores={blufm3=9}] at @s run playsound items.blufb3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={blufm3=9}] at @s run particle rex:bluf_attack
execute as @a[scores={blufm3=9}] at @s run particle rex:blupch2
execute as @a[scores={blufm3=9},tag=mode] at @s run particle rex:modebasic ^^1^1
execute as @a[scores={blufm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!blufm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic ~~1~
execute as @a[scores={blufm3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!blufm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic ~~1~
execute as @a[scores={blufm3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!blufm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic ~~1~
execute as @a[scores={blufm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!blufm3,tag=mode,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic1 ~~1~
execute as @a[scores={blufm3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!blufm3,tag=mode,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic1 ~~1~
execute as @a[scores={blufm3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!blufm3,tag=mode,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic1 ~~1~
execute as @a[scores={blufm3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={blufm3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={blufm3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={blufm3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={blufm3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={blufm3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={blufm3=25}] run tag @s remove blufm3
scoreboard players reset @a[scores={blufm3=26..}] blufm3

#m4 bluf
scoreboard objectives add blufm4 dummy
scoreboard players add @a[scores={blufm4=1..}] blufm4 1
execute as @a[scores={blufm4=2}] run tag @s add blufm4
execute as @a[scores={blufm4=6}] at @s run scriptevent rex:maju1

#bluf m4 hitbox and damage
execute as @a[scores={blufm4=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={blufm4=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={blufm4=8}] at @s run scoreboard players set @s multiplier 60
execute as @a[scores={blufm4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={blufm4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={blufm4=9}] at @s run scriptevent solo:damage
execute as @a[scores={blufm4=9}] at @s run scriptevent kb:bluf
execute as @a[scores={blufm4=9}] at @s run playsound items.blufb4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={blufm4=9}] at @s run particle rex:bluf_attack
execute as @a[scores={blufm4=9}] at @s run particle rex:blupch2
execute as @a[scores={blufm4=9},tag=mode] at @s run summon rex:bonar ^^^ facing ^^^1000
execute as @a[scores={blufm4=9},tag=mode] at @s run summon rex:bsc ^^^ facing ^^^1000
execute as @a[scores={blufm4=9},tag=mode] at @s run particle rex:modebasic ^^1^1
execute as @a[scores={blufm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!blufm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic ~~1~
execute as @a[scores={blufm4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!blufm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic ~~1~
execute as @a[scores={blufm4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!blufm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic ~~1~
execute as @a[scores={blufm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!blufm4,tag=mode,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic1 ~~1~
execute as @a[scores={blufm4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!blufm4,tag=mode,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic1 ~~1~
execute as @a[scores={blufm4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!blufm4,tag=mode,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:modebasic1 ~~1~
execute as @a[scores={blufm4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={blufm4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={blufm4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={blufm4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={blufm4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={blufm4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={blufm4=25}] run tag @s remove blufm4
scoreboard players reset @a[scores={blufm4=26..}] blufm4

#Mun M1 - M4

#m1 mun
scoreboard objectives add munm1 dummy
scoreboard players add @a[scores={munm1=1..}] munm1 1
execute as @a[scores={munm1=2}] run tag @s add munm1
execute as @a[scores={munm1=6}] at @s run scriptevent rex:maju1

#mun m1 hitbox and damage
execute as @a[scores={munm1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={munm1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={munm1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={munm1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={munm1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={munm1=9}] at @s run scriptevent solo:damage
execute as @a[scores={munm1=9}] at @s run playsound items.munslash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={munm1=9}] at @s run particle rex:munslash
execute as @a[scores={munm1=9}] at @s run particle rex:kdip
execute as @a[scores={munm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!munm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:mun_hit
execute as @a[scores={munm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!munm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:mun_hit
execute as @a[scores={munm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!munm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:mun_hit
execute as @a[scores={munm1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={munm1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={munm1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={munm1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={munm1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={munm1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={munm1=25}] run tag @s remove munm1
scoreboard players reset @a[scores={munm1=26..}] munm1

#m2 mun
scoreboard objectives add munm2 dummy
scoreboard players add @a[scores={munm2=1..}] munm2 1
execute as @a[scores={munm2=2}] run tag @s add munm2

#mun m2 hitbox and damage
execute as @a[scores={munm2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={munm2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={munm2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={munm2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={munm2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={munm2=9}] at @s run scriptevent solo:damage
execute as @a[scores={munm2=9}] at @s run playsound items.munslash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={munm2=9}] at @s run particle rex:munslash
execute as @a[scores={munm2=9}] at @s run particle rex:kdip
execute as @a[scores={munm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!munm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:mun_hit
execute as @a[scores={munm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!munm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:mun_hit
execute as @a[scores={munm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!munm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:mun_hit
execute as @a[scores={munm2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={munm2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={munm2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={munm2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={munm2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={munm2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={munm2=25}] run tag @s remove munm2
scoreboard players reset @a[scores={munm2=26..}] munm2

#m3 mun
scoreboard objectives add munm3 dummy
scoreboard players add @a[scores={munm3=1..}] munm3 1
execute as @a[scores={munm3=2}] run tag @s add munm3
execute as @a[scores={munm3=6}] at @s run scriptevent rex:maju1

#mun m3 hitbox and damage
execute as @a[scores={munm3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={munm3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={munm3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={munm3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={munm3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={munm3=9}] at @s run scriptevent solo:damage
execute as @a[scores={munm3=9}] at @s run playsound items.munslash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={munm3=9}] at @s run effect @e[r=4,tag=!munm3,type=!item,type=!armor_stand,type=!xp_orb] slowness 3 3 true
execute as @a[scores={munm3=9}] at @s run tag @e[r=4,tag=!munm3,type=!item,type=!armor_stand,type=!xp_orb] add jfg
execute as @a[scores={munm3=9}] at @s run tag @e[r=4,tag=!munm3,type=!item,type=!armor_stand,type=!xp_orb] add pusing
execute as @a[scores={munm3=9}] at @s run particle rex:muntajam
execute as @a[scores={munm3=9}] at @s run particle rex:munslash
execute as @a[scores={munm3=9}] at @s run particle rex:kdip
execute as @a[scores={munm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!munm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:mun_hit
execute as @a[scores={munm3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!munm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:mun_hit
execute as @a[scores={munm3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!munm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:mun_hit
execute as @a[scores={munm3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={munm3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={munm3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={munm3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={munm3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={munm3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={munm3=25}] run tag @s remove munm3
scoreboard players reset @a[scores={munm3=26..}] munm3

#m4 mun
scoreboard objectives add munm4 dummy
scoreboard players add @a[scores={munm4=1..}] munm4 1
execute as @a[scores={munm4=2}] run tag @s add munm4
execute as @a[scores={munm4=6}] at @s run scriptevent rex:mundur3

#mun m4 hitbox and damage
execute as @a[scores={munm4=8}] at @s run scoreboard players set @s radius 30
execute as @a[scores={munm4=8}] at @s run scoreboard players set @s radpos -10
execute as @a[scores={munm4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={munm4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={munm4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={munm4=9}] at @s run scriptevent solo:damage
execute as @a[scores={munm4=9}] at @s run summon rex:slashmun ^^1.5^1 facing ^^^1000
execute as @a[scores={munm4=9}] at @s run playsound items.munslash4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={munm4=9}] at @s run tag @e[tag=pusing] add miaw
execute as @a[scores={munm4=9}] at @s run particle rex:munslash
execute as @a[scores={munm4=9}] at @s run particle rex:munslash1
execute as @a[scores={munm4=9}] at @s run particle rex:kdip
execute as @a[scores={munm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!munm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:mun_hit
execute as @a[scores={munm4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!munm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:mun_hit
execute as @a[scores={munm4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!munm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:mun_hit
execute as @a[scores={munm4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={munm4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={munm4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={munm4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={munm4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={munm4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={munm4=25}] run tag @s remove munm4
scoreboard players reset @a[scores={munm4=26..}] munm4


#damage
scoreboard objectives add vit dummy
scoreboard objectives add sp dummy
scoreboard objectives add str dummy
scoreboard objectives add per dummy
scoreboard objectives add int dummy
scoreboard objectives add def dummy
scoreboard objectives add pen dummy
scoreboard objectives add critRate dummy
scoreboard objectives add critRate dummy
scoreboard objectives add critDMG dummy
scoreboard objectives add dmgbonus dummy
scoreboard objectives add placeholder dummy
scoreboard objectives add radius dummy
scoreboard objectives add radpos dummy
scoreboard objectives add multiplier dummy
scoreboard objectives add antiattack dummy

scoreboard players add @a vit 0
scoreboard players add @a sp 0
scoreboard players add @a str 0
scoreboard players add @a per 0
scoreboard players add @a int 0
scoreboard players add @a def 0
scoreboard players add @a pen 0
scoreboard players add @a critRate 0
scoreboard players add @a critRate 0
scoreboard players add @a critDMG 0
scoreboard players add @a dmgbonus 0
scoreboard players add @a placeholder 0
scoreboard players add @a radius 0
scoreboard players add @a radpos 0
scoreboard players add @a multiplier 0
scoreboard players add @a shadowkatanam1 0
scoreboard players add @a shadowkatanam2 0
scoreboard players add @a shadowkatanam3 0
scoreboard players add @a shadowkatanam4 0


