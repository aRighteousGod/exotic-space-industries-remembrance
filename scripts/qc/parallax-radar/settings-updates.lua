-- Set the test profile's default before Factorio creates its fresh map.
local limit=data.raw["int-setting"]["ei-max_updates_per_tick-runtime"]
limit.default_value=1
