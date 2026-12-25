import * as v1 from "@minecraft/server";
import * as v2 from "@minecraft/server-ui";
v1.world.afterEvents.itemUse.subscribe(p => {
  const v = p.source;
  const v2 = p.itemStack;
  if (v2.typeId === "titan:emote") {
    menu(v);
  }
});
const a = "§4สามารถกดย่อเพื่อยกเลิกอนิเมชั่น";
function menu(p2) {
  const v3 = new v2.ActionFormData();
  v3.title("TITAN Emote V2");
  v3.body("" + a);
  v3.button("Cancel Emote\n§cยกเลิกอนิเมชั่น", "textures/emotes/emote-cancel");
  v3.button("Camera\n§3ปรับมุมมอง", "textures/ui/camera-small");
  v3.button("Sit V1\n§aหมวดหมู่นั่งเวอร์ชั่นหนึ่ง", "textures/ui/sidebar_icons/emotes");
  v3.button("Sit V2\n§aหมวดหมู่นั่งเวอร์ชั่นสอง", "textures/ui/sidebar_icons/emotes");
  v3.button("Sleep\n§9หมวดหมู่นอน", "textures/ui/sidebar_icons/emotes");
  v3.button("General\n§gหมวดหมู่ทั่วไป", "textures/ui/sidebar_icons/emotes");
  v3.button("Standing pose\n§dหมวดหมู่ยืน", "textures/ui/sidebar_icons/emotes");
  v3.button("Funny\n§bหมวดหมู่ตลกๆ", "textures/ui/sidebar_icons/emotes");
  v3.button("Credit\n§6เครดิตผู้สร้างและข้อตกลง", "textures/emotes/titan_emote");
  v3.show(p2).then(p3 => {
    if (p3.selection === 0) {
      p2.runCommandAsync("playanimation @s animation.taekung.clear");
    }
    if (p3.selection === 1) {
      camera(p2);
    }
    if (p3.selection === 2) {
      sit(p2);
    }
    if (p3.selection === 3) {
      sit2(p2);
    }
    if (p3.selection === 4) {
      sleep(p2);
    }
    if (p3.selection === 5) {
      general(p2);
    }
    if (p3.selection === 6) {
      pose(p2);
    }
    if (p3.selection === 7) {
      funny(p2);
    }
    if (p3.selection === 8) {
      credit(p2);
    }
  });
}
function camera(p4) {
  const v4 = new v2.ActionFormData();
  v4.title("TITAN Emote > Camera");
  v4.body("");
  v4.button("First Person\n§2มุมมองปกติ");
  v4.button("Third Person Back\n§2มุมมองจากด้านหลัง");
  v4.button("Third Person Front\n§2มุมมองจากด้านหน้า");
  v4.button("Clear\n§4ใช้มุมมองที่ถูกตั้งค่าไว้");
  v4.button("§cReturn", "textures/ui/back_button_hover.png");
  v4.show(p4).then(p5 => {
    if (p5.selection === 0) {
      p4.runCommandAsync("camera @s set minecraft:first_person");
    }
    if (p5.selection === 1) {
      p4.runCommandAsync("camera @s set minecraft:third_person");
    }
    if (p5.selection === 2) {
      p4.runCommandAsync("camera @s set minecraft:third_person_front");
    }
    if (p5.selection === 3) {
      p4.runCommandAsync("camera @s clear");
    }
    if (p5.selection === 4) {
      return menu(p4);
    }
  });
}
const txem = "textures/emotes/";
const anm_sit = "animation.taekung.sit_";
const anm = "animation.taekung.";
const emt_sit = [{
  name: "ครุ่นคิด",
  id: "thoughtfully"
}, {
  name: "วางมือไว้ด้านหลัง",
  id: "withhands_back"
}, {
  name: "มือไว้หน้าแล้วขาพับไปด้านหลัง",
  id: "clg"
}, {
  name: "ไขว่ห้างนำมือกุมเข่า",
  id: "elegantly"
}, {
  name: "ขาซ้ายทับขาขวานำมือไว้ที่เข่า",
  id: "raslabon"
}, {
  name: "นั่งแบบสุภาพให้เกียรติ",
  id: "hok"
}];
function sit(p6) {
  const v5 = new v2.ActionFormData();
  v5.title("TITAN Emote > Sit V1");
  v5.body("" + a);
  emt_sit.forEach(p7 => {
    v5.button(p7.name, "" + txem + p7.id);
  });
  v5.button("§cReturn", "textures/ui/back_button_hover.png");
  v5.show(p6).then(p8 => {
    if (p8.selection <= emt_sit.length - 1) {
      p6.dimension.getPlayers().forEach(p9 => {
        p6.playAnimation("" + anm_sit + emt_sit[p8.selection].id, {
          players: [p9.name]
        });
      });
    } else {
      return menu(p6);
    }
  });
}
const emt_gen = [{
  name: "นั่ง",
  id: "sit"
}, {
  name: "ชูขึ้นสองมือ",
  id: "handsup"
}, {
  name: "ยกมือขวาขึ้น",
  id: "armstand_right"
}, {
  name: "ยกมือซ้ายขึ้น",
  id: "armstand_left"
}, {
  name: "ยกสองมือขึ้น",
  id: "armstand_hands"
}, {
  name: "พยักหน้า",
  id: "yes"
}, {
  name: "ส่ายหน้า",
  id: "no"
}, {
  name: "ต่อย (ไม่มีดาเมจ)",
  id: "action"
}, {
  name: "ยกแขนด้านข้างหนึ่งขึ้นไปยังด้านบน",
  id: "dab"
}, {
  name: "ปวดหัวและส่ายหน้า",
  id: "facepalm"
}, {
  name: "การจาม",
  id: "sneeze"
}];
function general(p10) {
  const v6 = new v2.ActionFormData();
  v6.title("TITAN Emote > General");
  v6.body("" + a);
  emt_gen.forEach(p11 => {
    v6.button(p11.name, "" + txem + p11.id);
  });
  v6.button("§cReturn", "textures/ui/back_button_hover.png");
  v6.show(p10).then(p12 => {
    if (p12.selection <= emt_gen.length - 1) {
      p10.dimension.getPlayers().forEach(p13 => {
        p10.playAnimation("" + anm + emt_gen[p12.selection].id, {
          players: [p13.name]
        });
      });
    } else {
      return menu(p10);
    }
  });
}
const txemsl = "textures/emotes/sleep_";
const anm_sl = "animation.taekung.sleep_";
const emt_sleep = [{
  name: "นอนแผ่",
  id: "1"
}, {
  name: "นอนหันข้าง\n§6ท่าทางขยับ",
  id: "2"
}, {
  name: "นอนขว้ำหน้า\n§6ท่าทางขยับ",
  id: "3"
}, {
  name: "นอน นำมือไว้ด้านหลังหัว",
  id: "4"
}, {
  name: "นอนเล่น มือซ้ายจับหน้า\n§6ท่าทางขยับ",
  id: "5"
}, {
  name: "นอนเงยหน้า",
  id: "6"
}];
function sleep(p14) {
  const v7 = new v2.ActionFormData();
  v7.title("TITAN Emote > Sleep");
  v7.body("" + a);
  emt_sleep.forEach(p15 => {
    v7.button(p15.name, "" + txemsl + p15.id);
  });
  v7.button("§cReturn", "textures/ui/back_button_hover.png");
  v7.show(p14).then(p16 => {
    if (p16.selection <= emt_sleep.length - 1) {
      p14.dimension.getPlayers().forEach(p17 => {
        p14.playAnimation("" + anm_sl + emt_sleep[p16.selection].id, {
          players: [p17.name]
        });
      });
    } else {
      return menu(p14);
    }
  });
}
const emt_pose = [{
  name: "นำมือไว้ด้านหลัง",
  id: "armstand_back"
}, {
  name: "นำมือไว้ด้านหน้า",
  id: "armstand_front"
}, {
  name: "ยืนพิง กอดอก",
  id: "hands_pose_1"
}, {
  name: "ยืนพิง กอดอก\n§6ท่าทางขยับ",
  id: "hands_pose_2"
}, {
  name: "กอดอก ขากว้าง",
  id: "hands_pose_3"
}, {
  name: "นำมือไว้ด้านข้าง",
  id: "hands_pose_4"
}, {
  name: "กำลังเอ็นดู นำมือไว้ด้านหลัง",
  id: "armstand_back_2"
}, {
  name: "ท่าถือปืน",
  id: "gun_stand"
}, {
  name: "มือสองข้างจับหัวแล้วหมุนๆ\n§6ท่าทางขยับ",
  id: "hands_withhead"
}];
function pose(p18) {
  const v8 = new v2.ActionFormData();
  v8.title("TITAN Emote > Standing pose");
  v8.body("" + a);
  emt_pose.forEach(p19 => {
    v8.button(p19.name, "" + txem + p19.id);
  });
  v8.button("§cReturn", "textures/ui/back_button_hover.png");
  v8.show(p18).then(p20 => {
    if (p20.selection <= emt_pose.length - 1) {
      p18.dimension.getPlayers().forEach(p21 => {
        p18.playAnimation("" + anm + emt_pose[p20.selection].id, {
          players: [p21.name]
        });
      });
    } else {
      return menu(p18);
    }
  });
}
const tcd = "§lAuthors: §rTITAN TOWN\n§lVersion: §r2.0.0\n§lLicense: §rNo Modification, Attribution Required\n§lDownload: §rhttps://discord.gg/nGhpmWHujA\n\n§cห้ามดัดแปลง, คัดลอกได้, เผยแพร่ได้แต่ต้องให้เครดิต";
function credit(p22) {
  const v9 = new v2.ActionFormData().title("TITAN Emote > Credit").body("" + tcd).button("§cReturn", "textures/ui/back_button_hover.png");
  v9.show(p22).then(p23 => {
    if (p23.selection === 0) {
      return menu(p22);
    }
  });
}
const txems = "textures/emotes/sit_";
const emt_sit2 = [{
  name: "นำมือไว้ด้านหน้าแล้วข้างขาออก",
  id: "clg2"
}, {
  name: "ยกขาขวาขึ้น นำมือซ้ายพิงไว้ที่เข่า",
  id: "withhand_1"
}, {
  name: "นั่งขัดสมาธิ นำมือไว้ด้านหลัง",
  id: "mdt"
}, {
  name: "นั่งพับเพียบ มือขวาดันพื้น",
  id: "xlg"
}, {
  name: "นั่งขัดสมาธิ นำมือไว้ด้านหน้า",
  id: "mdt_2"
}, {
  name: "ครุ่นคิด ยกขาขึ้น",
  id: "thoughtfully_2"
}, {
  name: "ยกขาสองข้างขึ้น นำมือกอดเข่า",
  id: "withhand_2"
}, {
  name: "นั่งเล่น นำมือกอดเข่า",
  id: "withhand_3"
}, {
  name: "ยกขาสองข้างขึ้น นำมือไว้ด้านข้าง",
  id: "withhand_4"
}];
function sit2(p24) {
  const v10 = new v2.ActionFormData().title("TITAN Emote > Sit V2").body("" + a);
  emt_sit2.forEach(p25 => {
    v10.button(p25.name, "" + txems + p25.id);
  });
  v10.button("§cReturn", "textures/ui/back_button_hover.png");
  v10.show(p24).then(p26 => {
    if (p26.selection <= emt_sit2.length - 1) {
      p24.dimension.getPlayers().forEach(p27 => {
        p24.playAnimation("" + anm_sit + emt_sit2[p26.selection].id, {
          players: [p27.name]
        });
      });
    } else {
      return menu(p24);
    }
  });
}
const emt_funny = [{
  name: "กางแขนเป็นตัวT",
  id: "t_pose"
}, {
  name: "โยกไปโยกมา ไวมากๆ\n§6ท่าทางขยับ",
  id: "funny_1"
}, {
  name: "โยกไปโยกมาย่อช้าๆ\n§6ท่าทางขยับ",
  id: "funny_2"
}, {
  name: "เหลือแค่หัวกับขา",
  id: "funny_3"
}, {
  name: "ก้มตัวลง มือแตะพื้นและกระโดด\n§6ท่าทางขยับ",
  id: "funny_4"
}, {
  name: "นำหัวมาถือ",
  id: "funny_5"
}, {
  name: "โยกไปโยกมา สำหรับไว้เดิน\n§6ท่าทางขยับ",
  id: "funny_6"
}, {
  name: "ท่าโนมตัวไปด้านหน้า ไมเคิลแจ็คสัน\n§6ท่าทางขยับ",
  id: "mjs"
}];
function funny(p28) {
  const v11 = new v2.ActionFormData().title("TITAN Emote > Funny").body("" + a);
  emt_funny.forEach(p29 => {
    v11.button(p29.name, "" + txem + p29.id);
  });
  v11.button("§cReturn", "textures/ui/back_button_hover.png");
  v11.show(p28).then(p30 => {
    if (p30.selection <= emt_funny.length - 1) {
      p28.dimension.getPlayers().forEach(p31 => {
        p28.playAnimation("" + anm + emt_funny[p30.selection].id, {
          players: [p31.name]
        });
      });
    } else {
      return menu(p28);
    }
  });
}
v1.system.runInterval(() => {
  v1.world.getAllPlayers().forEach(p32 => {
    if (p32.isSneaking) {
      p32.runCommandAsync("playanimation @s animation.taekung.clear");
    }
  });
});