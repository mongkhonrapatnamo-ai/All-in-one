/**
 * ทะเบียนของที่ใส่ได้ในตู้เสื้อผ้า
 *
 * eventPrefix ต้องตรงกับ event ใน BP/entities/player.json
 * prop คือที่เก็บค่าที่เลือกไว้ (component group ไม่ถูกเซฟข้ามเซสชัน ต้องสั่งซ้ำตอนเข้าเกม)
 *
 * หมวด model คือตัวที่ผูกกับสกิล - ใส่โมเดลไหน ได้สกิลตัวนั้น (ดู skills.js)
 */
export const CATEGORIES = [
    {
        id: "model",
        name: "§0§lโมเดลตัวละคร (Character)",
        icon: "textures/items/wardrobe1",
        eventPrefix: "mb:model_",
        prop: "mb:model",
        options: [
            { name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/items/wardrobe1" },
            { name: "§8§lรันกะ คุโรสึกิ (Ranka)", value: 1, icon: "textures/items/ink-squid" },
            { name: "§b§l烟玉 เยียนอวี้ (Yanyu)", value: 2, icon: "textures/items/dog-yanyu" },
            { name: "§5§lราเวลลา เวียร์ (Ravella)", value: 3, icon: "textures/items/bird-ravella" },
        ],
    },
    {
        id: "hat",
        name: "§0§lหมวก (Hat)",
        icon: "textures/items/wardrobe1",
        prop: "mb:hat",
        bit: 1,                     // ใช้ skin_id ร่วมกับหมวดอื่น คนละบิต
        options: [
            { name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/items/wardrobe1" },
            { name: "§8§lหมวกปลาหมึก (Squid)", value: 1, icon: "textures/items/ink-squid" },
        ],
    },
    {
        id: "body",
        name: "§0§lทรงตัว (Body)",
        icon: "textures/items/wardrobe1",
        prop: "mb:body",
        bit: 2,
        skinTexture: true,          // ใช้สกินของผู้เล่นเอง ไม่มี texture แยก
        options: [
            { name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/items/wardrobe1" },
            { name: "§d§lทรงตัว (Body)", value: 1, icon: "textures/items/wardrobe1" },
        ],
    },
    {
        id: "chest",
        name: "§0§lหน้าอก (Chest)",
        icon: "textures/items/wardrobe1",
        prop: "mb:chest",
        bit: 4,
        skinTexture: true,
        options: [
            { name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/items/wardrobe1" },
            { name: "§d§lหน้าอก (Chest)", value: 1, icon: "textures/items/wardrobe1" },
        ],
    },
];

/** หมวดที่แชร์ skin_id กัน - แต่ละหมวดกินคนละบิต ใส่พร้อมกันได้ */
export const BIT_CATEGORIES = CATEGORIES.filter((c) => c.bit);

/** event ที่ต้องสั่งเมื่อบิตรวมเป็นเลข n (ต้องมี mb:skin_0..7 ใน BP/entities/player.json) */
export const SKIN_EVENT = (n) => `mb:skin_${n}`;

/**
 * หน้าในเมนูตู้เสื้อผ้า
 *
 * list   = เข้าไปเลือกทีละแบบ (โมเดลตัวละคร - ใส่ได้ทีละตัว)
 * toggle = ทุกชิ้นอยู่หน้าเดียว กดใส่ กดซ้ำถอด ใส่พร้อมกันกี่ชิ้นก็ได้
 */
export const MENU_PAGES = [
    {
        id: "model",
        name: CATEGORIES[0].name,
        icon: "textures/items/wardrobe1",
        mode: "list",
        categories: [CATEGORIES[0]],
    },
    {
        id: "accessory",
        name: "§0§lหมวก & เครื่องประดับ (Accessory)",
        icon: "textures/items/ink-squid",
        mode: "toggle",
        categories: BIT_CATEGORIES,
    },
];

/** ค่าที่ถือว่า "ใส่อยู่" ของหมวดแบบกดสลับ */
export const onValueOf = (category) => category.options.find((o) => o.value !== 0)?.value ?? 1;

export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));

/** หมวดที่ผูกกับชุดสกิล */
export const SKILL_CATEGORY = "model";
