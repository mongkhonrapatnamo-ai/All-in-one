// services/db.js
const mongoose = require('mongoose');
const models = require('../models');
const { logAction } = require('../utils/logger');

async function connectDatabase(uri) {
  mongoose.set('strictQuery', true);
  await mongoose.connect(uri, { serverSelectionTimeoutMS: 10000 });
  // สร้าง index ให้ครบก่อนเริ่มทำงาน (unique index คือหัวใจของการกันซ้ำ)
  await Promise.all(Object.values(models).map((model) => model.init()));
  logAction('เชื่อมต่อฐานข้อมูล MongoDB แล้ว');
}

async function disconnectDatabase() {
  await mongoose.disconnect();
}

module.exports = { connectDatabase, disconnectDatabase };
