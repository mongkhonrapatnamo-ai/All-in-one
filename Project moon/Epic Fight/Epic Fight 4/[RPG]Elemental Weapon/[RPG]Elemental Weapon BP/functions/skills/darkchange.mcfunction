#add scoreboard
execute as @a at @s run scoreboard players add @s crimson 1
execute as @a at @s[scores={crimson=5}] run scoreboard players set @s crimson 1

#tellraw
tellraw @s[scores={crimson=1}] {"rawtext":[{"text":"§4[§l Crimson Charge ]"}]}
tellraw @s[scores={crimson=2}] {"rawtext":[{"text":"§4[ §l Blood Manipulation §c[Convergence] ]"}]}
tellraw @s[scores={crimson=3}] {"rawtext":[{"text":"§4[ §lCrimson Stab ]"}]}
tellraw @s[scores={crimson=4}] {"rawtext":[{"text":"§4[ §l Blood Manipulation §c[Cocoons] ]"}]}

#playsound and effect
playsound random.orb @s
effect @s blindness 1 1 true