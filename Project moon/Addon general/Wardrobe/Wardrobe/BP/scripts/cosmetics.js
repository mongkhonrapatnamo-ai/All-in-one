/**
 * สร้างโดย tools/build.py - อย่าแก้ด้วยมือ
 * แก้ผ่านหน้า UI (WardrobeManager.py) หรือ tools/wardrobe.json
 */
export const CATEGORIES = [
    {
        id: "clothes",
        name: "§0§lชุด (Outfit)",
        icon: "textures/ui/bunny/none",
        eventPrefix: "bunny:clothes_",
        prop: "bunny:clothes",
        options: [
            { name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
        ],
    },
    {
        id: "head",
        name: "§0§lทรงผม (Hairstyle)",
        icon: "textures/ui/bunny/none",
        eventPrefix: "bunny:head_",
        prop: "bunny:head",
        options: [
            { name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
        ],
    },
    {
        id: "band",
        name: "§0§lเครื่องประดับ (Accessory)",
        icon: "textures/ui/bunny/none",
        eventPrefix: "bunny:band_",
        prop: "bunny:band",
        options: [
            { name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
        ],
    },
];

export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));
