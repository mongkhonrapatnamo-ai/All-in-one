// handlers/index.js
// รวมทุกโมดูลไว้ที่เดียว: ส่ง interaction ไปทีละโมดูลจนกว่าจะมีโมดูลจัดการ
const modules = [
  require('./storefront'),
  require('./catalog'),
  require('./purchase'),
  require('./points'),
  require('./tickets'),
  require('./inventory'),
  require('./addonCalculator'),
  require('./orders'),
  require('./adminCommands'),
];

/** นิยามคำสั่ง slash ทั้งหมดในรูปแบบที่ Discord API ต้องการ */
function getCommandDefinitions() {
  return modules
    .flatMap((mod) => (typeof mod.commands === 'function' ? mod.commands() : []))
    .map((command) => command.toJSON());
}

/** คืน true ถ้ามีโมดูลจัดการ interaction นี้แล้ว */
async function routeInteraction(interaction) {
  for (const mod of modules) {
    if (await mod.handleInteraction(interaction)) return true;
  }
  return false;
}

module.exports = { getCommandDefinitions, routeInteraction };
