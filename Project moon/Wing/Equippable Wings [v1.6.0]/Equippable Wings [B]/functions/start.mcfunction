gamerule commandblockoutput true
gamerule sendcommandfeedback true

scoreboard objectives add joined dummy
scoreboard objectives add state dummy

scoreboard players add @a joined 0

tellraw @p[scores={joined=0}] {"rawtext":[{"text":"=== §l§bEquippable Wings§r ===\n     * A journey above *\n          §7[0.5.0-alpha]\n\nby §l§aMhafy§21016\n\n"}]}

scoreboard players reset * joined
scoreboard players set @a joined 1