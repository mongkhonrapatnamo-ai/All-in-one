/**
 * ทะเบียนของที่ใส่ได้ในตู้เสื้อผ้า
 *
 * eventPrefix ต้องตรงกับ event ใน BP/entities/player.json
 * prop คือที่เก็บค่าที่เลือกไว้ (component group ไม่ถูกเซฟข้ามเซสชัน ต้องสั่งซ้ำตอนเข้าเกม)
 *
 * แพ็กนี้มีชิ้นเดียว = หัวของริวซากิ ลูนาเรีย
 * ใส่หัวแล้วได้ชุดสกิลของริวซากิ ถอดแล้วสกิลหายไปด้วย (ดู skills.js)
 *
 * จะเพิ่มชิ้นอื่นทีหลังก็เติมใน CATEGORIES ได้เลย
 *   - หมวดแบบ eventPrefix ใช้ rl:model_N (mark_variant) ใส่ได้ทีละแบบ
 *   - หมวดแบบ bit    ใช้ rl:skin_N (skin_id) ใส่พร้อมกันหลายชิ้นได้
 */
export const CATEGORIES = [
    {
        id: "head",
        name: "§0§lหัว (Head)",
        icon: "textures/items/wardrobe1",
        eventPrefix: "rl:model_",
        prop: "rl:head",
        options: [
            { name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/items/wardrobe1" },
            { name: "§e§lริวซากิ ลูนาเรีย (Ryuzaki Lunaria)", value: 1, icon: "textures/items/ryuzaki_lunaria" },
        ],
    },
];

/** หมวดที่แชร์ skin_id กัน - แต่ละหมวดกินคนละบิต ใส่พร้อมกันได้ (ตอนนี้ยังไม่มี) */
export const BIT_CATEGORIES = CATEGORIES.filter((c) => c.bit);

/** event ที่ต้องสั่งเมื่อบิตรวมเป็นเลข n (มี rl:skin_0..7 ใน BP/entities/player.json) */
export const SKIN_EVENT = (n) => `rl:skin_${n}`;

/**
 * หน้าในเมนูตู้เสื้อผ้า
 *
 * list   = เข้าไปเลือกทีละแบบ (ใส่ได้ทีละอัน)
 * toggle = ทุกชิ้นอยู่หน้าเดียว กดใส่ กดซ้ำถอด ใส่พร้อมกันกี่ชิ้นก็ได้
 */
export const MENU_PAGES = [
    {
        id: "head",
        name: CATEGORIES[0].name,
        icon: "textures/items/ryuzaki_lunaria",
        mode: "list",
        categories: [CATEGORIES[0]],
    },
];

/** ค่าที่ถือว่า "ใส่อยู่" ของหมวดแบบกดสลับ */
export const onValueOf = (category) => category.options.find((o) => o.value !== 0)?.value ?? 1;

export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));

/** หมวดที่ผูกกับชุดสกิล */
export const SKILL_CATEGORY = "head";
