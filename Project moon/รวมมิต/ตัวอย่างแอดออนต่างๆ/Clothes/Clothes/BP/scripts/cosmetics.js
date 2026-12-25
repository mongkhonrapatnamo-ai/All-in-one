/**
 * ทะเบียนเครื่องแต่งกาย - ไฟล์นี้ถูกสร้างโดย tools/build.py - อย่าแก้ด้วยมือ
 * ให้แก้ที่ tools/wardrobe.json (หรือใช้โปรแกรม Wardrobe Studio) แล้วสั่ง build ใหม่
 */

export const MENU_TITLE = "ตู้เสื้อผ้า (Wardrobe)";

/** ช่องตัวเลขของผู้เล่นที่ใช้เก็บค่า - หนึ่งช่องใส่ได้หลายหมวด */
export const SLOTS = {
    "mark_variant": { event: "bunny:mark_variant_", categories: ["head"] },
    "skin_id": { event: "bunny:skin_id_", categories: ["band"] },
};

export const CATEGORIES = [
    {
        id: "head",
        name: "§0§lทรงผม (Hairstyle)",
        icon: "textures/ui/bunny/head",
        slot: "mark_variant",
        stride: 1,
        prop: "bunny:head",
        options: [
            { name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
            { name: "§5§lก", value: 1, icon: "textures/ui/bunny/head" },
        ],
    },
    {
        id: "band",
        name: "§0§lที่คาดผม (Headband)",
        icon: "textures/ui/bunny/none",
        slot: "skin_id",
        stride: 1,
        prop: "bunny:band",
        options: [
            { name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
        ],
    },
];

export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));
