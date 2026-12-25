/**
 * ทะเบียนเครื่องแต่งกาย - ไฟล์นี้ถูกสร้างโดย tools/build.py - อย่าแก้ด้วยมือ
 * ให้แก้ที่ tools/wardrobe.json (หรือใช้โปรแกรม Wardrobe Studio) แล้วสั่ง build ใหม่
 */

export const MENU_TITLE = "ตู้เสื้อผ้า (Wardrobe)";

/** ช่องตัวเลขของผู้เล่นที่ใช้เก็บค่า - หนึ่งช่องใส่ได้หลายหมวด */
export const SLOTS = {
    "variant": { event: "bunny:variant_", categories: ["head"] },
    "mark_variant": { event: "bunny:mark_variant_", categories: ["cat"] },
};

export const CATEGORIES = [
    {
        id: "head",
        name: "Head",
        icon: "textures/ui/bunny/nanfa7202_anastasia_anastasia_h1",
        slot: "variant",
        stride: 1,
        prop: "bunny:head",
        options: [
            { id: "", name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
            { id: "nanfa7202_anastasia_anastasia_h1", name: "§5§lAnastasia (Anastasia_H1)", value: 1, icon: "textures/ui/bunny/nanfa7202_anastasia_anastasia_h1", owners: ["xxsharkxxs"] },
            { id: "nanfa7202_anastasia_anastasia_h2", name: "§5§lAnastasia (Anastasia_H2)", value: 2, icon: "textures/ui/bunny/nanfa7202_anastasia_anastasia_h2", owners: ["nanfa7202"] },
            { id: "passakorn22", name: "§5§lสุริยะ นาคราช", value: 3, icon: "textures/ui/bunny/passakorn22", owners: ["passakorn22"] },
            { id: "deknumza_semagute_jiu_liu", name: "§5§lsemagute jiu liu", value: 4, icon: "textures/ui/bunny/deknumza_semagute_jiu_liu", owners: ["deknumza"] },
            { id: "patsaporn02_rin_kato", name: "§5§lRin kato", value: 5, icon: "textures/ui/bunny/patsaporn02_rin_kato", owners: ["patsaporn02"] },
            { id: "phat9761_nitro", name: "§5§lNitro", value: 6, icon: "textures/ui/bunny/phat9761_nitro", owners: ["phat9761"] },
            { id: "jellowbear_cherry", name: "§5§lcherry", value: 7, icon: "textures/ui/bunny/jellowbear_cherry", owners: ["jellowbear"] },
            { id: "soldsquash80176_ryuzaki_zavada", name: "§5§lRyuzaki Zavada", value: 8, icon: "textures/ui/bunny/soldsquash80176_ryuzaki_zavada", owners: ["soldsquash80176"] },
            { id: "whxsqz_ryuzaki_zayuri", name: "§5§lRyuzaki Zayuri", value: 9, icon: "textures/ui/bunny/whxsqz_ryuzaki_zayuri", owners: ["whxsqz"] },
            { id: "vestsin_tingting", name: "§5§ltingting", value: 10, icon: "textures/ui/bunny/vestsin_tingting", owners: ["vestsin"] },
            { id: "ko1789xdee", name: "§5§lМихаил Морозов", value: 11, icon: "textures/ui/bunny/ko1789xdee", owners: ["ko1789xdee"] },
            { id: "bread4876_luffy", name: "§5§lLuffy", value: 12, icon: "textures/ui/bunny/bread4876_luffy", owners: ["bread4876"] },
            { id: "imurnew_kamiya_toma", name: "§5§lKamiya Tōma", value: 13, icon: "textures/ui/bunny/imurnew_kamiya_toma", owners: ["imurnew"] },
            { id: "smile14494_zeraith_bladehart", name: "§5§lZeraith Bladehart", value: 14, icon: "textures/ui/bunny/smile14494_zeraith_bladehart", owners: ["smile14494"] },
            { id: "perinwza007_liriryora", name: "§5§lliriryora", value: 15, icon: "textures/ui/bunny/perinwza007_liriryora", owners: ["perinwza007"] },
            { id: "xillm010267_kozarova_hina", name: "§5§lKozarova Hina", value: 16, icon: "textures/ui/bunny/xillm010267_kozarova_hina", owners: ["xillm010267"] },
            { id: "maypewdekuan_darling_winter", name: "§5§lDarling Winter", value: 17, icon: "textures/ui/bunny/maypewdekuan_darling_winter", owners: ["maypewdekuan"] },
            { id: "natchaa054_lita", name: "§5§llita", value: 18, icon: "textures/ui/bunny/natchaa054_lita", owners: ["natchaa054"] },
            { id: "midnight_252701_fiona", name: "§5§lFiona", value: 19, icon: "textures/ui/bunny/midnight_252701_fiona", owners: ["midnight252701"] },
            { id: "jeongmin6556_hoshino_sayana", name: "§5§lhoshino sayana", value: 20, icon: "textures/ui/bunny/jeongmin6556_hoshino_sayana", owners: ["jeongmin6556"] },
            { id: "humguyaisus69_heo_mumyeong", name: "§5§lheo Mumyeong (ผมปิดหน้า)", value: 21, icon: "textures/ui/bunny/humguyaisus69_heo_mumyeong", owners: ["humguyaisus69"] },
            { id: "humguyaisus69_heo_mumyeong2", name: "§5§lheo Mumyeong (เห็นหน้า)", value: 22, icon: "textures/ui/bunny/humguyaisus69_heo_mumyeong2", owners: ["humguyaisus69"] },
            { id: "humguyaisus69_heo_mumyeong3", name: "§5§lheo Mumyeong (มีมงกุฎ)", value: 23, icon: "textures/ui/bunny/humguyaisus69_heo_mumyeong3", owners: ["humguyaisus69"] },
            { id: "humguyaisus69_heo_mumyeong4", name: "§5§lheo Mumyeong (ทรงผมเพิ่มเติม)", value: 24, icon: "textures/ui/bunny/humguyaisus69_heo_mumyeong4", owners: ["humguyaisus69"] },
            { id: "kukesan04_xiao_weihan", name: "§5§lXiao Weihan", value: 25, icon: "textures/ui/bunny/kukesan04_xiao_weihan", owners: ["kukesan04"] },
            { id: "dmsasans_aranop_nilsamut", name: "§5§lAranop Nilsamut", value: 26, icon: "textures/ui/bunny/dmsasans_aranop_nilsamut", owners: ["dmsasans"] },
            { id: "natnicha21687_violot_maxwell", name: "§5§lViolot maxwell", value: 27, icon: "textures/ui/bunny/natnicha21687_violot_maxwell", owners: ["natnicha21687"] },
            { id: "yuta58803641_minami_sera", name: "§5§lMinami Sera", value: 28, icon: "textures/ui/bunny/yuta58803641_minami_sera", owners: ["yuta58803641"] },
            { id: "pukpik2494_pp", name: "§5§lPP", value: 29, icon: "textures/ui/bunny/pukpik2494_pp", owners: ["pukpik2494"] },
            { id: "kalensia0o_jemila_lui", name: "§5§lJemiLa lui", value: 30, icon: "textures/ui/bunny/kalensia0o_jemila_lui", owners: ["kalensia0o"] },
            { id: "wriothesley7103_dottore", name: "§5§lDottore", value: 31, icon: "textures/ui/bunny/wriothesley7103_dottore", owners: ["wriothesley7103"] },
            { id: "aiiii916_run", name: "§5§lRun", value: 32, icon: "textures/ui/bunny/aiiii916_run", owners: ["aiiii916"] },
            { id: "dizzysheep98_kanin", name: "§5§lKanin", value: 33, icon: "textures/ui/bunny/dizzysheep98_kanin", owners: ["dizzysheep98"] },
            { id: "prit170_anchisa_rattanaphiphat", name: "§5§lAnchisa Rattanaphiphat", value: 34, icon: "textures/ui/bunny/prit170_anchisa_rattanaphiphat", owners: ["prit170"] },
            { id: "eeeesmi_thokwan", name: "§5§lThokwan", value: 35, icon: "textures/ui/bunny/eeeesmi_thokwan", owners: ["eeeesmi"] },
            { id: "nw7453_shirasaki_mio", name: "§5§lShirasaki Mio", value: 36, icon: "textures/ui/bunny/nw7453_shirasaki_mio", owners: ["nw7453"] },
            { id: "nomsod8144_shiki_kuro", name: "§5§lShiki Kuro", value: 37, icon: "textures/ui/bunny/nomsod8144_shiki_kuro", owners: ["nomsod8144"] },
            { id: "sam33662336_ming", name: "§5§lMing", value: 38, icon: "textures/ui/bunny/sam33662336_ming", owners: ["sam33662336"] },
            { id: "cewtable9660_mateo", name: "§5§lMateo", value: 39, icon: "textures/ui/bunny/cewtable9660_mateo", owners: ["cewtable9660"] },
            { id: "tot4381_narongrit_fahkhamram", name: "§5§lNarongrit Fahkhamram", value: 40, icon: "textures/ui/bunny/tot4381_narongrit_fahkhamram", owners: ["tot4381"] },
            { id: "h3l3na45_saito_hina_untitled203_20260921153543", name: "§5§lSaito Hina (Untitled203_20260921153543)", value: 41, icon: "textures/ui/bunny/h3l3na45_saito_hina_untitled203_20260921153543", owners: ["h3l3na45"] },
            { id: "h3l3na45_saito_hina_untitled203_20260921153546", name: "§5§lSaito Hina (Untitled203_20260921153546)", value: 42, icon: "textures/ui/bunny/h3l3na45_saito_hina_untitled203_20260921153546", owners: ["h3l3na45"] },
            { id: "pearlboobooko_saito_boo", name: "§5§lSaito Boo", value: 43, icon: "textures/ui/bunny/pearlboobooko_saito_boo", owners: ["pearlboobooko"] },
            { id: "smxlxxx2_stella_de_lamour", name: "§5§lStella de L‘amour", value: 44, icon: "textures/ui/bunny/smxlxxx2_stella_de_lamour", owners: ["smxlxxx2"] },
            { id: "fioneg_li_xinyang", name: "§5§lหลี่ ซินหยาง (Li Xinyang)", value: 45, icon: "textures/ui/bunny/fioneg_li_xinyang", owners: ["fioneg"] },
            { id: "novelgoose3835_yuki_takahashi_shin168", name: "§5§lYuki Takahashi (shin168)", value: 46, icon: "textures/ui/bunny/novelgoose3835_yuki_takahashi_shin168", owners: ["novelgoose3835"] },
            { id: "novelgoose3835_yuki_takahashi_shin888", name: "§5§lYuki Takahashi (shin888)", value: 47, icon: "textures/ui/bunny/novelgoose3835_yuki_takahashi_shin888", owners: ["novelgoose3835"] },
            { id: "snowypaper7739_aston_joe_calip_aston_aston1", name: "§5§lAston Joe Calip (Aston) (Aston1)", value: 48, icon: "textures/ui/bunny/snowypaper7739_aston_joe_calip_aston_aston1", owners: ["snowypaper7739"] },
            { id: "snowypaper7739_aston_joe_calip_aston_astongeo_1", name: "§5§lAston Joe Calip (Aston) (Aston.geo (1))", value: 49, icon: "textures/ui/bunny/snowypaper7739_aston_joe_calip_aston_astongeo_1", owners: ["snowypaper7739"] },
            { id: "acutebass8498_prite", name: "§5§lprite", value: 50, icon: "textures/ui/bunny/acutebass8498_prite", owners: ["acutebass8498"] },
            { id: "rinnn4451_akisora_minato", name: "§5§lAkisora Minato", value: 51, icon: "textures/ui/bunny/rinnn4451_akisora_minato", owners: ["rinnn4451"] },
            { id: "moel_moel6303_kurokawa_kureha", name: "§5§lKurokawa Kureha", value: 52, icon: "textures/ui/bunny/moel_moel6303_kurokawa_kureha", owners: ["moelmoel6303"] },
            { id: "pastelfish79479_sakurai_hota", name: "§5§lSakurai Hota", value: 53, icon: "textures/ui/bunny/pastelfish79479_sakurai_hota", owners: ["pastelfish79479"] },
            { id: "nemo_n5017_kaleb_dremor", name: "§5§lKaleb Dremor", value: 54, icon: "textures/ui/bunny/nemo_n5017_kaleb_dremor", owners: ["nemon5017"] },
            { id: "kivw_garnet", name: "§5§lgarnet", value: 55, icon: "textures/ui/bunny/kivw_garnet", owners: ["kivw"] },
        ],
    },
    {
        id: "cat",
        name: "อก",
        icon: "textures/ui/bunny/nanfa7202",
        slot: "mark_variant",
        stride: 1,
        prop: "bunny:cat",
        options: [
            { id: "", name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
            { id: "nanfa7202", name: "อก", value: 1, icon: "textures/ui/bunny/nanfa7202", owners: ["nanfa7202", "vestsin", "yuta58803641", "eeeesmi", "smxlxxx2", "fioneg", "moelmoel6303"] },
        ],
    },
];

export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));
