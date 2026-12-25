// ไฟล์นี้ไม่ได้ถูก import จาก main.js แต่ยังอยู่ในแพ็ก — validator ยังตรวจให้
import { helper } from "./helpers";        // ลืมใส่ .js
import { ActionFormData } from "@minecraft/server-ui"; // ไม่ได้ประกาศใน manifest

export async function loadRemoteConfig() {
  const res = await fetch("https://example.com/config.json"); // Bedrock ไม่มี fetch
  return res.json();
}
