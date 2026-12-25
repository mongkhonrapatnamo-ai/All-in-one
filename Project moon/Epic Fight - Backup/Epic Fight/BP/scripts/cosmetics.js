/**
 * ทะเบียนเครื่องแต่งกาย - ไฟล์นี้ถูกสร้างโดย tools/build.py
 * อย่าแก้ด้วยมือ ให้แก้ที่ tools/wardrobe.json แล้วรัน  python tools/build.py
 */
export const CATEGORIES = [
    {
        id: "clothes",
        name: "§0§lชุด (Outfit)",
        icon: "textures/ui/bunny/clothe1",
        eventPrefix: "bunny:clothe_",
        prop: "bunny:clothes",
        options: [
            { name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
            { name: "§5§lชุดเมด (Maid Dress)", value: 1, icon: "textures/ui/bunny/clothe1" },
            { name: "§b§lชุดเล่นผู้ชาย (Men's Casual)", value: 2, icon: "textures/ui/bunny/clothe2" },
            { name: "§a§lชุดคุณนายตื่นสายสีขาว (White Lounge Dress)", value: 3, icon: "textures/ui/bunny/clothe3" },
            { name: "§a§lชุดคุณนายตื่นสายสีดำ (Black Lounge Dress)", value: 4, icon: "textures/ui/bunny/clothe4" },
            { name: "§d§lชุดอาบน้ำหญิง (Women's Bathrobe)", value: 5, icon: "textures/ui/bunny/clothe5" },
            { name: "§d§lชุดว่ายน้ำหญิง (Women's Swimsuit)", value: 6, icon: "textures/ui/bunny/clothe6" },
            { name: "§b§lชุดอาบน้ำชาย (Men's Bathrobe)", value: 7, icon: "textures/ui/bunny/clothe7" },
        ],
    },
    {
        id: "head",
        name: "§0§lทรงผม (Hairstyle)",
        icon: "textures/ui/bunny/head1",
        eventPrefix: "bunny:head_",
        prop: "bunny:head",
        options: [
            { name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
            { name: "§0§lโรซาเรีย (Rosaria)", value: 1, icon: "textures/ui/bunny/head1" },
            { name: "§8§lโรซาลีน (Rosaline)", value: 2, icon: "textures/ui/bunny/head2" },
            { name: "§5§lดันเต ริชชี่ (Dante Ricci)", value: 3, icon: "textures/ui/bunny/head3" },
        ],
    },
    {
        id: "band",
        name: "§0§lที่คาดผม (Headband)",
        icon: "textures/ui/bunny/band1",
        eventPrefix: "bunny:band_",
        prop: "bunny:band",
        options: [
            { name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
            { name: "§b§lที่คาดผมเมด (Maid Headband)", value: 1, icon: "textures/ui/bunny/band1" },
        ],
    },
];

export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));
