
--setup

vanilla_model.HEAD:setVisible(false) 
vanilla_model.HAT:setVisible(false) 
vanilla_model.ARMOR:setVisible(false)
animations.model.eye:play() 

--head--

local squapi = require("SquAPI")
squapi.smoothHead(models.model.head,0.2,0.6,true)
squapi.eye(models.model.head.eye2,0.1,0.30,nul,nul)

--- Mouth ---


local keybindState = false

function pings.mouth(state)
    keybindState = state
    models.model.head.mouth:setVisible(state)
end

local mouthKey = keybinds:newKeybind("Keybind Name", "key.mouse.4")
mouthKey.press = function()
    pings.mouth(true)
end

mouthKey.release = function()
    pings.mouth(false)
end

--action_wheel setup

local mainPage = action_wheel:newPage()
local secondPage = action_wheel:newPage()
action_wheel:setPage(mainPage)

--action_wheel 1
local action1 = mainPage:newAction()
action1:title("หลับตา")
action1:item("minecraft:white_wool") 
action1:toggleItem("minecraft:red_wool")
action1:hoverColor(1,0,1)

function pings.action1Clicked(state)
  if state then 
    animations.model.open:stop()
    animations.model.sleep:play()
	animations.model.eye:stop()
  else 
    animations.model.open:play()
    animations.model.sleep:stop()
	animations.model.eye:play()
  end
end
action1:setOnToggle(pings.action1Clicked)