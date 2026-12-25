#m1 pt2

#Magma M1 - M4

#m1 magma
scoreboard objectives add magmam1 dummy
scoreboard players add @a[scores={magmam1=1..}] magmam1 1
execute as @a[scores={magmam1=2}] run tag @s add magmam1
execute as @a[scores={magmam1=6}] at @s run scriptevent rex:maju1

#magma m1 hitbox and damage
execute as @a[scores={magmam1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={magmam1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={magmam1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={magmam1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={magmam1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={magmam1=9}] at @s run scriptevent solo:damage
execute as @a[scores={magmam1=9}] at @s run playsound items.magmaslash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={magmam1=9}] at @s run particle rex:magma_attack
execute as @a[scores={magmam1=9}] at @s run particle rex:kdipmag
execute as @a[scores={magmam1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!magmam1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={magmam1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!magmam1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={magmam1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!magmam1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={magmam1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={magmam1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={magmam1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={magmam1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={magmam1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={magmam1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={magmam1=25}] run tag @s remove magmam1
scoreboard players reset @a[scores={magmam1=26..}] magmam1

#m2 magma
scoreboard objectives add magmam2 dummy
scoreboard players add @a[scores={magmam2=1..}] magmam2 1
execute as @a[scores={magmam2=2}] run tag @s add magmam2

#magma m2 hitbox and damage
execute as @a[scores={magmam2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={magmam2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={magmam2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={magmam2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={magmam2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={magmam2=9}] at @s run scriptevent solo:damage
execute as @a[scores={magmam2=9}] at @s run playsound items.magmaslash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={magmam2=9}] at @s run particle rex:magma_attack
execute as @a[scores={magmam2=9}] at @s run particle rex:kdipmag
execute as @a[scores={magmam2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!magmam2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={magmam2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!magmam2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={magmam2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!magmam2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={magmam2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={magmam2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={magmam2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={magmam2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={magmam2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={magmam2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={magmam2=25}] run tag @s remove magmam2
scoreboard players reset @a[scores={magmam2=26..}] magmam2

#m3 magma
scoreboard objectives add magmam3 dummy
scoreboard players add @a[scores={magmam3=1..}] magmam3 1
execute as @a[scores={magmam3=2}] run tag @s add magmam3
execute as @a[scores={magmam3=6}] at @s run scriptevent rex:maju1

#magma m3 hitbox and damage
execute as @a[scores={magmam3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={magmam3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={magmam3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={magmam3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={magmam3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={magmam3=9}] at @s run scriptevent solo:damage
execute as @a[scores={magmam3=9}] at @s run playsound items.magmaslash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={magmam3=9}] at @s run particle rex:magma_attack
execute as @a[scores={magmam3=9}] at @s run particle rex:kdipmag
execute as @a[scores={magmam3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!magmam3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={magmam3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!magmam3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={magmam3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!magmam3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={magmam3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={magmam3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={magmam3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={magmam3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={magmam3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={magmam3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={magmam3=25}] run tag @s remove magmam3
scoreboard players reset @a[scores={magmam3=26..}] magmam3

#m4 magma
scoreboard objectives add magmam4 dummy
scoreboard players add @a[scores={magmam4=1..}] magmam4 1
execute as @a[scores={magmam4=2}] run tag @s add magmam4
execute as @a[scores={magmam4=6}] at @s run scriptevent no:mundur1

#magma m4 hitbox and damage
execute as @a[scores={magmam4=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={magmam4=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={magmam4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={magmam4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={magmam4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={magmam4=9}] at @s run scriptevent solo:damage
execute as @a[scores={magmam4=9}] at @s run playsound items.magmaslash4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={magmam4=9}] at @s run particle rex:magma_attack
execute as @a[scores={magmam4=9}] at @s run camerashake add @s 0.5 0.5 positional
execute as @a[scores={magmam4=9}] at @s run particle rex:kdipmag
execute as @a[scores={magmam4=9}] at @s run particle rex:lavakeh
execute as @a[scores={magmam4=9}] at @s run summon rex:col ~~~ facing ^^^1000
execute as @a[scores={magmam4=9}] at @s run scriptevent kb:attackmagma
execute as @a[scores={magmam4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!magmam4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={magmam4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!magmam4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={magmam4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!magmam4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={magmam4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={magmam4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={magmam4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={magmam4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={magmam4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={magmam4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={magmam4=25}] run tag @s remove magmam4
scoreboard players reset @a[scores={magmam4=26..}] magmam4

#Plaguevo M1 - M4

#m1 plaguevo
scoreboard objectives add plaguevom1 dummy
scoreboard players add @a[scores={plaguevom1=1..}] plaguevom1 1
execute as @a[scores={plaguevom1=2}] run tag @s add plaguevom1
execute as @a[scores={plaguevom1=6}] at @s run scriptevent rex:maju1

#plaguevo m1 hitbox and damage
execute as @a[scores={plaguevom1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={plaguevom1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={plaguevom1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={plaguevom1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={plaguevom1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={plaguevom1=9}] at @s run scriptevent solo:damage
execute as @a[scores={plaguevom1=9}] at @s run playsound items.plaguevo1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={plaguevom1=9}] at @s run particle rex:plaguevo_attack
execute as @a[scores={plaguevom1=9}] at @s run particle rex:kdiplag
execute as @a[scores={plaguevom1=9}] at @s run particle rex:sekul
execute as @a[scores={plaguevom1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!plaguevom1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:plaguevo_hit
execute as @a[scores={plaguevom1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!plaguevom1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:plaguevo_hit
execute as @a[scores={plaguevom1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!plaguevom1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:plaguevo_hit
execute as @a[scores={plaguevom1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={plaguevom1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={plaguevom1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={plaguevom1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={plaguevom1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={plaguevom1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={plaguevom1=25}] run tag @s remove plaguevom1
scoreboard players reset @a[scores={plaguevom1=26..}] plaguevom1

#m2 plaguevo
scoreboard objectives add plaguevom2 dummy
scoreboard players add @a[scores={plaguevom2=1..}] plaguevom2 1
execute as @a[scores={plaguevom2=2}] run tag @s add plaguevom2
execute as @a[scores={plaguevom2=6}] at @s run scriptevent rex:maju1

#plaguevo m2 hitbox and damage
execute as @a[scores={plaguevom2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={plaguevom2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={plaguevom2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={plaguevom2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={plaguevom2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={plaguevom2=9}] at @s run scriptevent solo:damage
execute as @a[scores={plaguevom2=9}] at @s run playsound items.plaguevo2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={plaguevom2=9}] at @s run particle rex:plaguevo_attack
execute as @a[scores={plaguevom2=9}] at @s run particle rex:kdiplag
execute as @a[scores={plaguevom2=9}] at @s run particle rex:sekul
execute as @a[scores={plaguevom2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!plaguevom2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:plaguevo_hit
execute as @a[scores={plaguevom2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!plaguevom2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:plaguevo_hit
execute as @a[scores={plaguevom2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!plaguevom2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:plaguevo_hit
execute as @a[scores={plaguevom2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={plaguevom2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={plaguevom2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={plaguevom2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={plaguevom2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={plaguevom2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={plaguevom2=25}] run tag @s remove plaguevom2
scoreboard players reset @a[scores={plaguevom2=26..}] plaguevom2

#m3 plaguevo
scoreboard objectives add plaguevom3 dummy
scoreboard players add @a[scores={plaguevom3=1..}] plaguevom3 1
execute as @a[scores={plaguevom3=2}] run tag @s add plaguevom3
execute as @a[scores={plaguevom3=6}] at @s run scriptevent no:up2

#plaguevo m3 hitbox and damage
execute as @a[scores={plaguevom3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={plaguevom3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={plaguevom3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={plaguevom3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={plaguevom3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={plaguevom3=6}] at @s run scriptevent kb:attackplague
execute as @a[scores={plaguevom3=9}] at @s run scriptevent solo:damage
execute as @a[scores={plaguevom3=9}] at @s run playsound items.plaguevo3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={plaguevom3=9}] at @s run particle rex:plaguevo_attack
execute as @a[scores={plaguevom3=9}] at @s run particle rex:kdiplag
execute as @a[scores={plaguevom3=9}] at @s run particle rex:sekul
execute as @a[scores={plaguevom3=9}] at @s run particle rex:poislash3
execute as @a[scores={plaguevom3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!plaguevom3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:plaguevo_hit
execute as @a[scores={plaguevom3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!plaguevom3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:plaguevo_hit
execute as @a[scores={plaguevom3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!plaguevom3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:plaguevo_hit
execute as @a[scores={plaguevom3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={plaguevom3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={plaguevom3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={plaguevom3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={plaguevom3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={plaguevom3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={plaguevom3=25}] run tag @s remove plaguevom3
scoreboard players reset @a[scores={plaguevom3=26..}] plaguevom3

#m4 plaguevo
scoreboard objectives add plaguevom4 dummy
scoreboard players add @a[scores={plaguevom4=1..}] plaguevom4 1
execute as @a[scores={plaguevom4=2}] run tag @s add plaguevom4
execute as @a[scores={plaguevom4=5}] at @s run scriptevent rex:down1

#plaguevo m4 hitbox and damage
execute as @a[scores={plaguevom4=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={plaguevom4=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={plaguevom4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={plaguevom4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={plaguevom4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={plaguevom4=9}] at @s run scriptevent kb:attackplaguedown
execute as @a[scores={plaguevom4=9}] at @s run scriptevent solo:damage
execute as @a[scores={plaguevom4=9}] at @s run playsound items.plaguevo4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={plaguevom4=9}] at @s run particle rex:plaguevo_attack
execute as @a[scores={plaguevom4=9}] at @s run camerashake add @s 0.5 0.5 positional
execute as @a[scores={plaguevom4=9}] at @s run particle rex:kdiplag
execute as @a[scores={plaguevom4=9}] at @s run particle rex:sekulebar
execute as @a[scores={plaguevom4=9}] at @s run particle rex:danjo
execute as @a[scores={plaguevom4=9}] at @s run particle rex:sekul
execute as @a[scores={plaguevom4=9}] at @s run particle rex:poi
execute as @a[scores={plaguevom4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!plaguevom4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:plaguevo_hit
execute as @a[scores={plaguevom4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!plaguevom4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:plaguevo_hit
execute as @a[scores={plaguevom4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!plaguevom4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:plaguevo_hit
execute as @a[scores={plaguevom4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={plaguevom4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={plaguevom4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={plaguevom4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={plaguevom4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={plaguevom4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={plaguevom4=25}] run tag @s remove plaguevom4
scoreboard players reset @a[scores={plaguevom4=26..}] plaguevom4


#Earth M1 - M4

#m1 earth
scoreboard objectives add earthm1 dummy
scoreboard players add @a[scores={earthm1=1..}] earthm1 1
execute as @a[scores={earthm1=2}] run tag @s add earthm1
execute as @a[scores={earthm1=6}] at @s run scriptevent rex:maju1

#earth m1 hitbox and damage
execute as @a[scores={earthm1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={earthm1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={earthm1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={earthm1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={earthm1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={earthm1=9}] at @s run scriptevent solo:damage
execute as @a[scores={earthm1=9}] at @s run playsound items.gravity_slash1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={earthm1=9}] at @s run particle rex:earth_attack
execute as @a[scores={earthm1=9}] at @s run playsound items.earthslash1 @a[r=30]
execute as @a[scores={earthm1=9}] at @s run summon rex:mango ~~~ facing ^^^1000
execute as @a[scores={earthm1=9}] at @s run particle rex:sanda
execute as @a[scores={earthm1=9}] at @s run particle rex:sand
execute as @a[scores={earthm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!earthm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={earthm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!earthm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={earthm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!earthm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={earthm1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={earthm1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={earthm1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={earthm1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={earthm1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={earthm1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={earthm1=25}] run tag @s remove earthm1
scoreboard players reset @a[scores={earthm1=26..}] earthm1

#m2 earth
scoreboard objectives add earthm2 dummy
scoreboard players add @a[scores={earthm2=1..}] earthm2 1
execute as @a[scores={earthm2=2}] run tag @s add earthm2

#earth m2 hitbox and damage
execute as @a[scores={earthm2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={earthm2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={earthm2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={earthm2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={earthm2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={earthm2=9}] at @s run scriptevent solo:damage
execute as @a[scores={earthm2=9}] at @s run playsound items.gravity_slash2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={earthm2=9}] at @s run particle rex:earth_attack
execute as @a[scores={earthm2=9}] at @s run playsound items.earthslash2 @a[r=30]
execute as @a[scores={earthm2=9}] at @s run particle rex:sanda
execute as @a[scores={earthm2=9}] at @s run particle rex:sand
execute as @a[scores={earthm2=9}] at @s run summon rex:mango ~~~ facing ^^^1000
execute as @a[scores={earthm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!earthm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={earthm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!earthm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={earthm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!earthm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={earthm2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={earthm2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={earthm2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={earthm2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={earthm2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={earthm2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={earthm2=25}] run tag @s remove earthm2
scoreboard players reset @a[scores={earthm2=26..}] earthm2

#m3 earth
scoreboard objectives add earthm3 dummy
scoreboard players add @a[scores={earthm3=1..}] earthm3 1
execute as @a[scores={earthm3=2}] run tag @s add earthm3
execute as @a[scores={earthm3=6}] at @s run scriptevent rex:maju1

#earth m3 hitbox and damage
execute as @a[scores={earthm3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={earthm3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={earthm3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={earthm3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={earthm3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={earthm3=9}] at @s run scriptevent solo:damage
execute as @a[scores={earthm3=9}] at @s run playsound items.gravity_slash3 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={earthm3=9}] at @s run particle rex:earth_attack
execute as @a[scores={earthm3=9}] at @s run tag @e[r=4,tag=!earthm3,type=!item,type=!armor_stand,type=!xp_orb] add pusing
execute as @a[scores={earthm3=9}] at @s run playsound items.earthslash3 @a[r=30]
execute as @a[scores={earthm3=9}] at @s run camerashake add @s 0.3 0.3 positional
execute as @a[scores={earthm3=9}] at @s run particle rex:sanda
execute as @a[scores={earthm3=9}] at @s run particle rex:sand
execute as @a[scores={earthm3=9}] at @s run particle rex:sandsa
execute as @a[scores={earthm3=9}] at @s run particle rex:sandimpas
execute as @a[scores={earthm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!earthm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={earthm3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!earthm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={earthm3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!earthm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={earthm3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={earthm3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={earthm3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={earthm3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={earthm3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={earthm3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={earthm3=25}] run tag @s remove earthm3
scoreboard players reset @a[scores={earthm3=26..}] earthm3

#m4 earth
scoreboard objectives add earthm4 dummy
scoreboard players add @a[scores={earthm4=1..}] earthm4 1
execute as @a[scores={earthm4=2}] run tag @s add earthm4

#earth m4 hitbox and damage
execute as @a[scores={earthm4=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={earthm4=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={earthm4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={earthm4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={earthm4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={earthm4=9}] at @s run scriptevent solo:damage
execute as @a[scores={earthm4=9}] at @s run scriptevent kb:earthm4
execute as @a[scores={earthm4=9}] at @s run playsound items.gravity_slash4 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={earthm4=9}] at @s run particle rex:earth_attack
execute as @a[scores={earthm4=9}] at @s run playsound items.earthslash4 @a[r=30]
execute as @a[scores={earthm4=9}] at @s run playanimation @s animation.earth.attack4
execute as @a[scores={earthm4=9}] at @s run camerashake add @s 0.5 0.5 positional
execute as @a[scores={earthm4=9}] at @s run summon rex:spuik ~~~ facing ^^^1000
execute as @a[scores={earthm4=9}] at @s run particle rex:sanda
execute as @a[scores={earthm4=9}] at @s run particle rex:sand
execute as @a[scores={earthm4=9}] at @s run particle rex:sands
execute as @a[scores={earthm4=9}] at @s run particle rex:sandimpas
execute as @a[scores={earthm4=9}] at @s run particle rex:sanduar
execute as @a[scores={earthm4=9}] at @s run summon rex:pec
execute as @a[scores={earthm4=9}] at @s run particle rex:retaksan
execute as @a[scores={earthm4=9}] at @s run particle rex:ground
execute as @a[scores={earthm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!earthm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={earthm4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!earthm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={earthm4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!earthm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={earthm4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={earthm4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={earthm4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={earthm4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={earthm4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={earthm4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={earthm4=25}] run tag @s remove earthm4
scoreboard players reset @a[scores={earthm4=26..}] earthm4

#Thunder M1 - M4

#m1 thunder
scoreboard objectives add thunderm1 dummy
scoreboard players add @a[scores={thunderm1=1..}] thunderm1 1
execute as @a[scores={thunderm1=2}] run tag @s add thunderm1
execute as @a[scores={thunderm1=6}] at @s run scriptevent rex:maju1

#thunder m1 hitbox and damage
execute as @a[scores={thunderm1=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={thunderm1=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={thunderm1=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={thunderm1=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={thunderm1=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={thunderm1=9}] at @s run scriptevent solo:damage
execute as @a[scores={thunderm1=9}] at @s run playsound items.evo1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={thunderm1=9}] at @s run particle rex:ptrfirediluk
execute as @a[scores={thunderm1=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!munm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={thunderm1=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!munm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={thunderm1=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!munm1,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={thunderm1=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={thunderm1=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={thunderm1=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={thunderm1=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={thunderm1=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={thunderm1=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={thunderm1=25}] run tag @s remove thunderm1
scoreboard players reset @a[scores={thunderm1=26..}] thunderm1
execute as @a[scores={thunderm2=6}] at @s run scriptevent rex:maju1

#m2 thunder
scoreboard objectives add thunderm2 dummy
scoreboard players add @a[scores={thunderm2=1..}] thunderm2 1
execute as @a[scores={thunderm2=2}] run tag @s add thunderm2

#thunder m2 hitbox and damage
execute as @a[scores={thunderm2=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={thunderm2=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={thunderm2=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={thunderm2=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={thunderm2=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={thunderm2=9}] at @s run scriptevent solo:damage
execute as @a[scores={thunderm2=9}] at @s run scriptevent hp:restore_small
execute as @a[scores={thunderm2=9}] at @s run playsound items.evo1 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={thunderm2=9}] at @s run particle rex:ptrfirediluk
execute as @a[scores={thunderm2=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!thunderm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={thunderm2=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!thunderm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={thunderm2=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!thunderm2,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={thunderm2=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={thunderm2=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={thunderm2=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={thunderm2=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={thunderm2=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={thunderm2=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={thunderm2=25}] run tag @s remove thunderm2
scoreboard players reset @a[scores={thunderm2=26..}] thunderm2

#m3 thunder
scoreboard objectives add thunderm3 dummy
scoreboard players add @a[scores={thunderm3=1..}] thunderm3 1
execute as @a[scores={thunderm3=2}] run tag @s add thunderm3
execute as @a[scores={thunderm3=6}] at @s run scriptevent rex:maju1

#thunder m3 hitbox and damage
execute as @a[scores={thunderm3=8}] at @s run scoreboard players set @s radius 25
execute as @a[scores={thunderm3=8}] at @s run scoreboard players set @s radpos -5
execute as @a[scores={thunderm3=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={thunderm3=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={thunderm3=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={thunderm3=9}] at @s run scriptevent solo:damage
execute as @a[scores={thunderm3=9}] at @s run scriptevent hp:restore_small
execute as @a[scores={thunderm3=9}] at @s run playsound items.tret @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={thunderm3=9}] at @s run particle rex:ptrfirediluk
execute as @a[scores={thunderm3=9}] at @s run particle rex:ptrfirediluk
execute as @a[scores={thunderm3=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!thunderm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:ptrfirediluk
execute as @a[scores={thunderm3=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!thunderm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:ptrfirediluk
execute as @a[scores={thunderm3=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!thunderm3,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:ptrfirediluk
execute as @a[scores={thunderm3=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={thunderm3=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={thunderm3=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={thunderm3=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={thunderm3=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={thunderm3=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={thunderm3=25}] run tag @s remove thunderm3
scoreboard players reset @a[scores={thunderm3=26..}] thunderm3

#m4 thunder
scoreboard objectives add thunderm4 dummy
scoreboard players add @a[scores={thunderm4=1..}] thunderm4 1
execute as @a[scores={thunderm4=2}] run tag @s add thunderm4
execute as @a[scores={thunderm4=6}] at @s run scriptevent rex:maju6

#thunder m4 hitbox and damage
execute as @a[scores={thunderm4=8}] at @s run scoreboard players set @s radius 45
execute as @a[scores={thunderm4=8}] at @s run scoreboard players set @s radpos -20
execute as @a[scores={thunderm4=8}] at @s run scoreboard players set @s multiplier 100
execute as @a[scores={thunderm4=8}] at @s run scoreboard players set @s critDMG 10
execute as @a[scores={thunderm4=8}] at @s run scoreboard players set @s critRate 15
execute as @a[scores={thunderm4=9}] at @s run scriptevent solo:damage
execute as @a[scores={thunderm4=9}] at @s run playsound items.evo2 @a[r=30] ~ ~ ~ 1.1 1 1
execute as @a[scores={thunderm4=9}] at @s run particle rex:ptrimpact
execute as @a[scores={thunderm4=9}] at @s run particle rex:ptrfirediluk
execute as @a[scores={thunderm4=9}] at @s run particle rex:slashis
execute as @a[scores={thunderm4=9}] at @s anchored feet positioned ^^^2 run execute at @e[r=2,tag=!thunderm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={thunderm4=9}] at @s anchored feet positioned ^^^3 run execute at @e[r=2,tag=!thunderm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={thunderm4=9}] at @s anchored feet positioned ^^^4 run execute at @e[r=1.5,tag=!thunderm4,type=!item,type=!armor_stand,type=!xp_orb,family=!damage] run particle rex:grav_hit
execute as @a[scores={thunderm4=9}] at @s run camerashake add @s 0.6 0.2 positional
execute as @a[scores={thunderm4=10}] at @s run scoreboard players reset @s radius
execute as @a[scores={thunderm4=10}] at @s run scoreboard players reset @s radpos
execute as @a[scores={thunderm4=10}] at @s run scoreboard players reset @s multiplier
execute as @a[scores={thunderm4=10}] at @s run scoreboard players reset @s critDMG
execute as @a[scores={thunderm4=10}] at @s run scoreboard players reset @s critRate

execute as @a[scores={thunderm4=25}] run tag @s remove thunderm4
scoreboard players reset @a[scores={thunderm4=26..}] thunderm4
