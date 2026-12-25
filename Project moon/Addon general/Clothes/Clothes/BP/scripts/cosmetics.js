/**
 * ทะเบียนเครื่องแต่งกาย - ไฟล์นี้ถูกสร้างโดย tools/build.py - อย่าแก้ด้วยมือ
 * ให้แก้ที่ tools/wardrobe.json (หรือใช้โปรแกรม Wardrobe Studio) แล้วสั่ง build ใหม่
 */

export const MENU_TITLE = "ตู้เสื้อผ้า (Wardrobe)";

/** ช่องตัวเลขของผู้เล่นที่ใช้เก็บค่า - หนึ่งช่องใส่ได้หลายหมวด */
export const SLOTS = {
};

export const CATEGORIES = [
];

export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));
