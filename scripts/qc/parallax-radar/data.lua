local api=require("__parallax-radar__.lib.registration")
local fleet=api.new("esir-qc-native-tests","qc-parallax","external")
fleet.chassis[2].runtime=false
api.register(fleet)
