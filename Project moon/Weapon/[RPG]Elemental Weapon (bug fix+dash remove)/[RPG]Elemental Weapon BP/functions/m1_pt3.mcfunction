#m1 part3

#Darkn M1 - M4

#m1 darkn
scoreboard objectives add darknm1 dummy
scoreboard players add @a[scores={darknm1=1..}] darknm1 1
execute as @a[scores={darknm1=2}] run tag @s add darknm1
execute as @a[scores={darknm1=6}] at @s run scriptevent rex:maju1

#darkn m1 hitbox and damage
execute as @a[scores={darknm1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={darknm1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={darknm1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={darknm1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={darknm1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={darknm1=9}] at @s run scriptevent solo:damage
execute as @a[scores={darknm1=9}] at @s run playsound items.darknslash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={darknm1=9}] at @s run particle rex:dakam
execute as @a[scores={darknm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!darknm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={darknm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!darknm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={darknm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!darknm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={darknm1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={darknm1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={darknm1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={darknm1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={darknm1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={darknm1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={darknm1=25}] run tag @s remove darknm1
scoreboard players reset @a[scores={darknm1=26..}] darknm1

#m2 darkn
scoreboard objectives add darknm2 dummy
scoreboard players add @a[scores={darknm2=1..}] darknm2 1
execute as @a[scores={darknm2=2}] run tag @s add darknm2
execute as @a[scores={darknm2=6}] at @s run scriptevent rex:maju1

#darkn m2 hitbox and damage
execute as @a[scores={darknm2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={darknm2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={darknm2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={darknm2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={darknm2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={darknm2=9}] at @s run scriptevent solo:damage
execute as @a[scores={darknm2=9}] at @s run playsound items.darknslash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={darknm2=9}] at @s run particle rex:dakam
execute as @a[scores={darknm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!darknm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={darknm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!darknm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={darknm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!darknm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={darknm2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={darknm2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={darknm2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={darknm2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={darknm2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={darknm2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={darknm2=25}] run tag @s remove darknm2
scoreboard players reset @a[scores={darknm2=26..}] darknm2

#m3 darkn
scoreboard objectives add darknm3 dummy
scoreboard players add @a[scores={darknm3=1..}] darknm3 1
execute as @a[scores={darknm3=2}] run tag @s add darknm3
execute as @a[scores={darknm3=6}] at @s run scriptevent rex:maju1

#darkn m3 hitbox and damage
execute as @a[scores={darknm3=8}] at @s run scoreboard players set @s radius 35
execute as @a[scores={darknm3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={darknm3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={darknm3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={darknm3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={darknm3=9}] at @s run scriptevent solo:damage
execute as @a[scores={darknm3=9}] at @s run playsound items.darknslash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={darknm3=9}] at @s run particle rex:dakam
execute as @a[scores={darknm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!darknm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={darknm3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!darknm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={darknm3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!darknm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={darknm3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={darknm3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={darknm3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={darknm3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={darknm3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={darknm3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={darknm3=25}] run tag @s remove darknm3
scoreboard players reset @a[scores={darknm3=26..}] darknm3

#m4 darkn
scoreboard objectives add darknm4 dummy
scoreboard players add @a[scores={darknm4=1..}] darknm4 1
execute as @a[scores={darknm4=2}] run tag @s add darknm4
execute as @a[scores={darknm4=6}] at @s run scriptevent no:forward3

#darkn m4 hitbox and damage
execute as @a[scores={darknm4=8}] at @s run scoreboard players set @s radius 35
execute as @a[scores={darknm4=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={darknm4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={darknm4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={darknm4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={darknm4=9}] at @s run scriptevent solo:damage
execute as @a[scores={darknm4=9}] at @s run playsound items.darknslash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={darknm4=9}] at @s run camerashake add @s 0.5 0.5 positional
execute as @a[scores={darknm4=9}] at @s run particle rex:dakam
execute as @a[scores={darknm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!darknm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={darknm4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!darknm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={darknm4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!darknm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={darknm4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={darknm4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={darknm4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={darknm4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={darknm4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={darknm4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={darknm4=25}] run tag @s remove darknm4
scoreboard players reset @a[scores={darknm4=26..}] darknm4

#Crim M1 - M4

#m1 crim
scoreboard objectives add crimm1 dummy
scoreboard players add @a[scores={crimm1=1..}] crimm1 1
execute as @a[scores={crimm1=2}] run tag @s add crimm1
execute as @a[scores={crimm1=6}] at @s run scriptevent rex:maju1

#crim m1 hitbox and damage
execute as @a[scores={crimm1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={crimm1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={crimm1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={crimm1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={crimm1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={crimm1=9}] at @s run scriptevent solo:damage
execute as @a[scores={crimm1=9}] at @s run playsound items.crim1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={crimm1=9}] at @s run particle rex:crimledd ~ ~ ~
execute as @a[scores={crimm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=3,tag=!crimm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:crim_hit
execute as @a[scores={crimm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!crimm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:crim_hit
execute as @a[scores={crimm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!crimm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:crim_hit
execute as @a[scores={crimm1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={crimm1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={crimm1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={crimm1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={crimm1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={crimm1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={crimm1=25}] run tag @s remove crimm1
scoreboard players reset @a[scores={crimm1=26..}] crimm1

#m2 crim
scoreboard objectives add crimm2 dummy
scoreboard players add @a[scores={crimm2=1..}] crimm2 1
execute as @a[scores={crimm2=2}] run tag @s add crimm2
execute as @a[scores={crimm2=6}] at @s run scriptevent rex:maju1

#crim m2 hitbox and damage
execute as @a[scores={crimm2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={crimm2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={crimm2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={crimm2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={crimm2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={crimm2=9}] at @s run scriptevent solo:damage
execute as @a[scores={crimm2=9}] at @s run playsound items.crim2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={crimm2=9}] at @s run particle rex:crimledd ~ ~ ~
execute as @a[scores={crimm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=3,tag=!crimm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:crim_hit
execute as @a[scores={crimm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!crimm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:crim_hit
execute as @a[scores={crimm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!crimm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:crim_hit
execute as @a[scores={crimm2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={crimm2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={crimm2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={crimm2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={crimm2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={crimm2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={crimm2=25}] run tag @s remove crimm2
scoreboard players reset @a[scores={crimm2=26..}] crimm2

#m3 crim
scoreboard objectives add crimm3 dummy
scoreboard players add @a[scores={crimm3=1..}] crimm3 1
execute as @a[scores={crimm3=2}] run tag @s add crimm3
execute as @a[scores={crimm3=6}] at @s run scriptevent rex:maju1

#crim m3 hitbox and damage
execute as @a[scores={crimm3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={crimm3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={crimm3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={crimm3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={crimm3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={crimm3=9}] at @s run scriptevent solo:damage
execute as @a[scores={crimm3=9}] at @s run playsound items.crim3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={crimm3=9}] at @s run particle rex:crimledd ~ ~ ~
execute as @a[scores={crimm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=3,tag=!crimm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:crim_hit
execute as @a[scores={crimm3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!crimm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:crim_hit
execute as @a[scores={crimm3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!crimm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:crim_hit
execute as @a[scores={crimm3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={crimm3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={crimm3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={crimm3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={crimm3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={crimm3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={crimm3=25}] run tag @s remove crimm3
scoreboard players reset @a[scores={crimm3=26..}] crimm3

#m4 crim
scoreboard objectives add crimm4 dummy
scoreboard players add @a[scores={crimm4=1..}] crimm4 1
execute as @a[scores={crimm4=2}] run tag @s add crimm4
execute as @a[scores={crimm4=6}] at @s run scriptevent rex:maju5

#crim m4 hitbox and damage
execute as @a[scores={crimm4=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={crimm4=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={crimm4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={crimm4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={crimm4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={crimm4=9}] at @s run scriptevent solo:damage
execute as @a[scores={crimm4=9}] at @s run playsound items.crim4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={crimm4=9}] at @s run particle rex:crimled ~ ~ ~
execute as @a[scores={crimm4=9}] at @s run execute at @e[r=4,tag=!crimm4,type=!item,type=!armor_stand,type=!xp_orb] run particle rex:drh ~ ~1 ~
execute as @a[scores={crimm4=9}] at @s run tag @e[r=4,tag=!crimm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] add bocor
execute as @a[scores={crimm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=3,tag=!crimm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:crim_hit
execute as @a[scores={crimm4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!crimm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:crim_hit
execute as @a[scores={crimm4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!crimm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:crim_hit
execute as @a[scores={crimm4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={crimm4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={crimm4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={crimm4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={crimm4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={crimm4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={crimm4=25}] run tag @s remove crimm4
scoreboard players reset @a[scores={crimm4=26..}] crimm4

#Api M1 - M4

#m1 api
scoreboard objectives add apim1 dummy
scoreboard players add @a[scores={apim1=1..}] apim1 1
execute as @a[scores={apim1=2}] run tag @s add apim1
execute as @a[scores={apim1=6}] at @s run scriptevent rex:maju1

#api m1 hitbox and damage
execute as @a[scores={apim1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={apim1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={apim1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={apim1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={apim1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={apim1=9}] at @s run scriptevent solo:damage
execute as @a[scores={apim1=9}] at @s run playsound items.flameslash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={apim1=9}] at @s run particle rex:apasi
execute as @a[scores={apim1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!apim1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={apim1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!apim1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={apim1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!apim1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={apim1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={apim1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={apim1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={apim1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={apim1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={apim1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={apim1=25}] run tag @s remove apim1
scoreboard players reset @a[scores={apim1=26..}] apim1

#m2 api
scoreboard objectives add apim2 dummy
scoreboard players add @a[scores={apim2=1..}] apim2 1
execute as @a[scores={apim2=2}] run tag @s add apim2
execute as @a[scores={apim2=6}] at @s run scriptevent rex:maju1

#api m2 hitbox and damage
execute as @a[scores={apim2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={apim2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={apim2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={apim2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={apim2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={apim2=9}] at @s run scriptevent solo:damage
execute as @a[scores={apim2=9}] at @s run playsound items.flameslash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={apim2=9}] at @s run particle rex:apasi
execute as @a[scores={apim2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!apim2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={apim2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!apim2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={apim2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!apim2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={apim2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={apim2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={apim2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={apim2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={apim2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={apim2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={apim2=25}] run tag @s remove apim2
scoreboard players reset @a[scores={apim2=26..}] apim2

#m3 api
scoreboard objectives add apim3 dummy
scoreboard players add @a[scores={apim3=1..}] apim3 1
execute as @a[scores={apim3=2}] run tag @s add apim3
execute as @a[scores={apim3=6}] at @s run scriptevent rex:maju1

#api m3 hitbox and damage
execute as @a[scores={apim3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={apim3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={apim3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={apim3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={apim3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={apim3=9}] at @s run scriptevent solo:damage
execute as @a[scores={apim3=9}] at @s run playsound items.flameslash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={apim3=9}] at @s run particle rex:apasi
execute as @a[scores={apim3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!apim3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={apim3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!apim3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={apim3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!apim3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={apim3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={apim3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={apim3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={apim3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={apim3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={apim3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={apim3=25}] run tag @s remove apim3
scoreboard players reset @a[scores={apim3=26..}] apim3

#m4 api
scoreboard objectives add apim4 dummy
scoreboard players add @a[scores={apim4=1..}] apim4 1
execute as @a[scores={apim4=2}] run tag @s add apim4
execute as @a[scores={apim4=6}] at @s run scriptevent rex:maju5

#api m4 hitbox and damage
execute as @a[scores={apim4=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={apim4=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={apim4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={apim4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={apim4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={apim4=9}] at @s run scriptevent solo:damage
execute as @a[scores={apim4=9}] at @s run playsound items.flameslash4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={apim4=9}] at @s run camerashake add @s 0.5 0.5 positional
execute as @a[scores={apim4=9}] at @s run particle rex:apasi
execute as @a[scores={apim4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!apim4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={apim4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!apim4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={apim4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!apim4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={apim4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={apim4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={apim4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={apim4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={apim4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={apim4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={apim4=25}] run tag @s remove apim4
scoreboard players reset @a[scores={apim4=26..}] apim4

#Trid M1 - M4

#m1 trid
scoreboard objectives add tridm1 dummy
scoreboard players add @a[scores={tridm1=1..}] tridm1 1
execute as @a[scores={tridm1=2}] run tag @s add tridm1
execute as @a[scores={tridm1=6}] at @s run scriptevent rex:maju3

#trid m1 hitbox and damage
execute as @a[scores={tridm1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={tridm1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={tridm1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={tridm1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={tridm1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={tridm1=9}] at @s run scriptevent solo:damage
execute as @a[scores={tridm1=9}] at @s run playsound items.tridslash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={tridm1=9}] at @s run particle rex:watai
execute as @a[scores={tridm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!tridm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={tridm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!tridm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={tridm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!tridm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={tridm1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={tridm1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={tridm1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={tridm1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={tridm1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={tridm1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={tridm1=25}] run tag @s remove tridm1
scoreboard players reset @a[scores={tridm1=26..}] tridm1

#m2 trid
scoreboard objectives add tridm2 dummy
scoreboard players add @a[scores={tridm2=1..}] tridm2 1
execute as @a[scores={tridm2=2}] run tag @s add tridm2
execute as @a[scores={tridm2=6}] at @s run scriptevent rex:maju1

#trid m2 hitbox and damage
execute as @a[scores={tridm2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={tridm2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={tridm2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={tridm2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={tridm2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={tridm2=9}] at @s run scriptevent solo:damage
execute as @a[scores={tridm2=9}] at @s run playsound items.tridslash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={tridm2=9}] at @s run particle rex:watai
execute as @a[scores={tridm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!tridm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={tridm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!tridm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={tridm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!tridm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={tridm2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={tridm2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={tridm2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={tridm2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={tridm2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={tridm2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={tridm2=25}] run tag @s remove tridm2
scoreboard players reset @a[scores={tridm2=26..}] tridm2

#m3 trid
scoreboard objectives add tridm3 dummy
scoreboard players add @a[scores={tridm3=1..}] tridm3 1
execute as @a[scores={tridm3=2}] run tag @s add tridm3
execute as @a[scores={tridm3=6}] at @s run scriptevent rex:maju1

#trid m3 hitbox and damage
execute as @a[scores={tridm3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={tridm3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={tridm3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={tridm3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={tridm3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={tridm3=9}] at @s run scriptevent solo:damage
execute as @a[scores={tridm3=9}] at @s run playsound items.tridslash3 @a[r=30] ~ ~ ~ 1.1 1 
execute as @a[scores={tridm3=9}] at @s run particle rex:watai
execute as @a[scores={tridm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!tridm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={tridm3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!tridm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={tridm3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!tridm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={tridm3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={tridm3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={tridm3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={tridm3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={tridm3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={tridm3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={tridm3=25}] run tag @s remove tridm3
scoreboard players reset @a[scores={tridm3=26..}] tridm3

#m4 trid
scoreboard objectives add tridm4 dummy
scoreboard players add @a[scores={tridm4=1..}] tridm4 1
execute as @a[scores={tridm4=2}] run tag @s add tridm4
execute as @a[scores={tridm4=6}] at @s run scriptevent rex:upmaju2

#trid m4 hitbox and damage
execute as @a[scores={tridm4=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={tridm4=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={tridm4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={tridm4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={tridm4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={tridm4=9}] at @s run scriptevent solo:damage
execute as @a[scores={tridm4=9}] at @s run scriptevent kb:tridm4
execute as @a[scores={tridm4=9}] at @s run playsound items.tridslash4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={tridm4=9}] at @s run particle rex:watai
execute as @a[scores={tridm4=9}] at @s run particle rex:drip
execute as @a[scores={tridm4=9}] at @s run particle rex:hitwata
execute as @a[scores={tridm4=9}] at @s run particle rex:apasi
execute as @a[scores={tridm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!tridm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={tridm4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!tridm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={tridm4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!tridm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={tridm4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={tridm4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={tridm4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={tridm4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={tridm4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={tridm4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={tridm4=25}] run tag @s remove tridm4
scoreboard players reset @a[scores={tridm4=26..}] tridm4


#Gret M1 - M4

#m1 gret
scoreboard objectives add gretm1 dummy
scoreboard players add @a[scores={gretm1=1..}] gretm1 1
execute as @a[scores={gretm1=2}] run tag @s add gretm1
execute as @a[scores={gretm1=6}] at @s run scriptevent rex:maju1

#gret m1 hitbox and damage
execute as @a[scores={gretm1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={gretm1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={gretm1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={gretm1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={gretm1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={gretm1=9}] at @s run scriptevent solo:damage
execute as @a[scores={gretm1=9}] at @s run playsound items.zdevslash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gretm1=9}] at @s run particle rex:gretpix
execute as @a[scores={gretm1=9}] at @s run particle rex:gretledd ~ ~ ~
execute as @a[scores={gretm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!gretm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=3,tag=!gretm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=4,tag=!gretm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretm1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={gretm1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={gretm1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={gretm1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={gretm1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={gretm1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={gretm1=25}] run tag @s remove gretm1
scoreboard players reset @a[scores={gretm1=26..}] gretm1

#m2 gret
scoreboard objectives add gretm2 dummy
scoreboard players add @a[scores={gretm2=1..}] gretm2 1
execute as @a[scores={gretm2=2}] run tag @s add gretm2
execute as @a[scores={gretm2=6}] at @s run scriptevent rex:maju1

#gret m2 hitbox and damage
execute as @a[scores={gretm2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={gretm2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={gretm2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={gretm2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={gretm2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={gretm2=9}] at @s run scriptevent solo:damage
execute as @a[scores={gretm2=9}] at @s run playsound items.zdevslash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gretm2=9}] at @s run particle rex:gretpix
execute as @a[scores={gretm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!gretm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=3,tag=!gretm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=4,tag=!gretm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretm2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={gretm2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={gretm2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={gretm2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={gretm2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={gretm2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={gretm2=25}] run tag @s remove gretm2
scoreboard players reset @a[scores={gretm2=26..}] gretm2

#m3 gret
scoreboard objectives add gretm3 dummy
scoreboard players add @a[scores={gretm3=1..}] gretm3 1
execute as @a[scores={gretm3=2}] run tag @s add gretm3
execute as @a[scores={gretm3=6}] at @s run scriptevent rex:maju2

#gret m3 hitbox and damage
execute as @a[scores={gretm3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={gretm3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={gretm3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={gretm3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={gretm3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={gretm3=9}] at @s run scriptevent solo:damage
execute as @a[scores={gretm3=9}] at @s run scriptevent kb:gretm3
execute as @a[scores={gretm3=9}] at @s run playsound items.zdevslash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gretm3=9}] at @s run particle rex:gretpix
execute as @a[scores={gretm3=9}] at @s run particle rex:gretledd
execute as @a[scores={gretm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!gretm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretm3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!gretm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretm3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!gretm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretm3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={gretm3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={gretm3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={gretm3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={gretm3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={gretm3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={gretm3=25}] run tag @s remove gretm3
scoreboard players reset @a[scores={gretm3=26..}] gretm3

#m4 gret
scoreboard objectives add gretm4 dummy
scoreboard players add @a[scores={gretm4=1..}] gretm4 1
execute as @a[scores={gretm4=2}] run tag @s add gretm4
execute as @a[scores={gretm4=6}] at @s run scriptevent rex:maju4

#gret m4 hitbox and damage
execute as @a[scores={gretm4=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={gretm4=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={gretm4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={gretm4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={gretm4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={gretm4=9}] at @s run scriptevent solo:damage
execute as @a[scores={gretm4=9}] at @s run playsound items.zdevslash4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={gretm4=9}] at @s run particle rex:gretpix
execute as @a[scores={gretm4=9}] at @s run particle rex:gretpix
execute as @a[scores={gretm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!gretm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretm4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=3,tag=!gretm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretm4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=4,tag=!gretm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:dev
execute as @a[scores={gretm4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={gretm4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={gretm4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={gretm4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={gretm4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={gretm4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={gretm4=25}] run tag @s remove gretm4
scoreboard players reset @a[scores={gretm4=26..}] gretm4
