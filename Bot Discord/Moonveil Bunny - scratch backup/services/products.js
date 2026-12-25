// services/products.js
const { Product } = require('../models');
const { randomCode } = require('../utils/random');
const { ShopError } = require('../utils/errors');

async function generateProductCode() {
  for (let attempt = 0; attempt < 5; attempt += 1) {
    const code = `MB-${randomCode(6)}`;
    if (!(await Product.exists({ code }))) return code;
  }
  throw new ShopError('CODE_FAILED', 'สร้างรหัสสินค้าไม่สำเร็จ กรุณาลองใหม่อีกครั้ง');
}

function listActiveProducts(category) {
  return Product.find({ category, active: true }).sort({ name: 1 }).lean();
}

function findActiveProduct(code) {
  return Product.findOne({ code, active: true }).lean();
}

function findProduct(code) {
  return Product.findOne({ code }).lean();
}

async function createProduct(data) {
  const code = await generateProductCode();
  return Product.create({ ...data, code });
}

module.exports = {
  listActiveProducts,
  findActiveProduct,
  findProduct,
  createProduct,
};
