-- Required during data-updates, before main-mod final presentation registration.
-- The module cache preserves this exact donor for later A/B fixtures, including
-- after the shipping purge catalogue is populated.
return table.deepcopy(data.raw["fluid-turret"]["ei-geothermal-purge-turret"])
