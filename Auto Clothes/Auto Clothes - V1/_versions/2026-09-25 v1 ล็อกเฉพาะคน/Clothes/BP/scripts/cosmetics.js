/**
 * ทะเบียนเครื่องแต่งกาย - ไฟล์นี้ถูกสร้างโดย tools/build.py - อย่าแก้ด้วยมือ
 * ให้แก้ที่ tools/wardrobe.json (หรือใช้โปรแกรม Wardrobe Studio) แล้วสั่ง build ใหม่
 */

export const MENU_TITLE = "ตู้เสื้อผ้า (Wardrobe)";

/** ช่องตัวเลขของผู้เล่นที่ใช้เก็บค่า - หนึ่งช่องใส่ได้หลายหมวด */
export const SLOTS = {
    "variant": { event: "bunny:variant_", categories: ["skin"] },
    "mark_variant": { event: "bunny:mark_variant_", categories: ["accessories"] },
    "skin_id": { event: "bunny:skin_id_", categories: ["head"] },
};

export const CATEGORIES = [
    {
        id: "skin",
        name: "Skin",
        icon: "textures/ui/bunny/dmsasans_1",
        slot: "variant",
        stride: 1,
        prop: "bunny:skin",
        options: [
            { id: "", name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
            { id: "dmsasans_1", name: "§5§lสกิน 1", value: 1, icon: "textures/ui/bunny/dmsasans_1", owners: ["dmsasans"] },
            { id: "dmsasans_2", name: "§5§lสกิน 2", value: 2, icon: "textures/ui/bunny/dmsasans_2", owners: ["dmsasans"] },
            { id: "dmsasans_3", name: "§5§lสกิน 3", value: 3, icon: "textures/ui/bunny/dmsasans_3", owners: ["dmsasans"] },
            { id: "xxsharkxxs_1", name: "§5§lสกิน 1", value: 4, icon: "textures/ui/bunny/xxsharkxxs_1", owners: ["xxsharkxxs"] },
            { id: "xxsharkxxs_2", name: "§5§lสกิน 2", value: 5, icon: "textures/ui/bunny/xxsharkxxs_2", owners: ["xxsharkxxs"] },
        ],
    },
    {
        id: "accessories",
        name: "Accessories",
        icon: "textures/ui/bunny/dmsasans_squid",
        slot: "mark_variant",
        stride: 1,
        prop: "bunny:accessories",
        options: [
            { id: "", name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
            { id: "dmsasans_squid", name: "§5§lsquid", value: 1, icon: "textures/ui/bunny/dmsasans_squid", owners: ["dmsasans"] },
            { id: "dmsasans_yanyu", name: "§5§lyanyu", value: 2, icon: "textures/ui/bunny/dmsasans_yanyu", owners: ["dmsasans"] },
            { id: "xxsharkxxs_ear_yanyu", name: "§5§lear_yanyu", value: 3, icon: "textures/ui/bunny/xxsharkxxs_ear_yanyu", owners: ["xxsharkxxs"] },
        ],
    },
    {
        id: "head",
        name: "Head",
        icon: "textures/ui/bunny/dmsasans_anastasia_h2",
        slot: "skin_id",
        stride: 1,
        prop: "bunny:head",
        options: [
            { id: "", name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
            { id: "dmsasans_anastasia_h2", name: "§5§lAnastasia_H2", value: 1, icon: "textures/ui/bunny/dmsasans_anastasia_h2", owners: ["dmsasans"] },
            { id: "xxsharkxxs_anastasia_h1", name: "§5§lAnastasia_H1", value: 2, icon: "textures/ui/bunny/xxsharkxxs_anastasia_h1", owners: ["xxsharkxxs"] },
        ],
    },
];

export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));
