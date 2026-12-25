// ============================================================
//  Moonveil Bunny — Supabase Edge Function: verify-payment
//  Deploy: supabase functions deploy verify-payment
// ============================================================

import { serve } from "https://deno.land/std@0.168.0/http/server.ts";
import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers":
    "authorization, x-client-info, apikey, content-type",
};

function json(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { ...corsHeaders, "Content-Type": "application/json" },
  });
}

function normalizePhone(p: string): string {
  return p.replace(/\D/g, "").replace(/^(0066|66)/, "0");
}

async function sha256(text: string): Promise<string> {
  const buf = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(text)
  );
  return Array.from(new Uint8Array(buf))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

// ── Main Handler ─────────────────────────────────────────────
serve(async (req) => {
  if (req.method === "OPTIONS") {
    return new Response("ok", { headers: corsHeaders });
  }

  try {
    const { orderId, slipBase64, orderData } = await req.json();

    if (!slipBase64) {
      return json({ success: false, error: "กรุณาแนบสลิปการโอนเงิน" }, 400);
    }
    if (!orderId || !orderData) {
      return json({ success: false, error: "ข้อมูลออเดอร์ไม่ครบ" }, 400);
    }

    // ── Hash สลิป (ใช้ detect ซ้ำ) ───────────────────────────
    const slipHash = await sha256(slipBase64);

    // ── Supabase client (ใช้ตลอด) ────────────────────────────
    const supabase = createClient(
      Deno.env.get("SUPABASE_URL")!,
      Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!
    );

    // ── ตรวจสลิปซ้ำก่อนเลย (fail-secure) ───────────────────────
    {
      const { data: dupSlip, error: dupErr } = await supabase
        .from("used_slips")
        .select("hash")
        .eq("hash", slipHash)
        .maybeSingle();
      if (dupErr) {
        console.error("used_slips check error:", dupErr);
        return json(
          { success: false, error: "ระบบตรวจสอบสลิปมีปัญหา กรุณาลองใหม่อีกครั้ง" },
          500
        );
      }
      if (dupSlip) {
        return json(
          { success: false, error: "สลิปนี้ถูกใช้ยืนยันไปแล้ว — ไม่สามารถใช้สลิปซ้ำได้" },
          400
        );
      }
    }

    // ── EasySlip verification ──────────────────────────────────
    const easySlipKey = Deno.env.get("EASYSLIP_API_KEY") ?? "";
    if (!easySlipKey) {
      return json({ success: false, error: "ระบบยังไม่พร้อม (ไม่มี API key)" }, 500);
    }

    const easyRes = await fetch("https://developer.easyslip.com/api/v1/verify", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${easySlipKey}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ image: slipBase64 }),
    });

    const easyData = await easyRes.json();

    if (!easyData?.data) {
      const errMsg = easyData?.message ?? "อ่านสลิปไม่ได้";
      return json(
        { success: false, error: `ตรวจสลิปไม่ผ่าน: ${errMsg} — กรุณาถ่ายรูปให้ชัดและครบทั้งใบ` },
        400
      );
    }

    const slip = easyData.data;
    const transRef: string = slip.transRef ?? "";

    // ── Check slip age (reject if > 10 minutes old) ───────────
    if (slip.date) {
      const slipTime = new Date(slip.date).getTime();
      const nowTime = Date.now();
      const diffMinutes = (nowTime - slipTime) / 60000;
      if (diffMinutes > 10) {
        return json(
          {
            success: false,
            error: `สลิปหมดอายุ — สลิปนี้โอนเมื่อ ${Math.floor(diffMinutes)} นาทีที่แล้ว (อนุญาตสูงสุด 10 นาที)`,
          },
          400
        );
      }
    }

    // ── Check amount ───────────────────────────────────────────
    const slipAmount: number = slip.amount?.amount ?? 0;
    const orderTotal: number = Number(orderData.total);

    if (Math.abs(slipAmount - orderTotal) > 1) {
      return json(
        {
          success: false,
          error: `จำนวนเงินไม่ตรง — สลิป ฿${slipAmount.toFixed(2)} แต่ยอดสั่งซื้อ ฿${orderTotal.toFixed(2)}`,
        },
        400
      );
    }

    // ── Check receiver phone (log only) ───────────────────────
    const shopPhone = Deno.env.get("PROMPTPAY_PHONE") ?? "";
    const receiverPhone: string = slip.receiver?.account?.value ?? "";
    if (shopPhone && normalizePhone(receiverPhone) !== normalizePhone(shopPhone)) {
      console.warn(`Phone mismatch: slip=${receiverPhone} shop=${shopPhone}`);
    }

    console.log(`Slip OK — amount=${slipAmount} orderTotal=${orderTotal} transRef=${transRef} hash=${slipHash.substring(0,8)}...`);

    // ── บันทึกสลิปที่ใช้แล้ว (ก่อน save order) ──────────────
    try {
      await supabase.from("used_slips").insert({
        hash: slipHash,
        trans_ref: transRef || null,
        order_id: orderId,
      }).throwOnError();
    } catch (e) {
      console.warn("Could not save to used_slips:", e);
      // ไม่ block — แต่ log ไว้
    }

    // ── Fetch download URLs + save order ──────────────────────
    let downloads: { id: string; name: string; url: string }[] = [];
    try {
      const itemIds = (orderData.items as { id: string }[]).map((i) => i.id);
      const { data: productRows } = await supabase
        .from("products")
        .select("id, download_url")
        .in("id", itemIds);

      downloads = (orderData.items as { id: string; name: string }[]).map((item) => ({
        id: item.id,
        name: item.name,
        url: productRows?.find((p) => p.id === item.id)?.download_url ?? "#",
      }));

      await supabase.from("orders").upsert({
        id: orderId,
        customer_name: orderData.name ?? "",
        customer_email: orderData.email ?? "",
        customer_discord: orderData.discord ?? "",
        items: orderData.items,
        total: orderTotal,
        status: "paid",
        slip_ref: transRef || null,
        slip_amount: slipAmount,
        download_data: downloads,
      }).throwOnError();

    } catch (dbErr) {
      console.error("DB error (non-fatal):", dbErr);
      downloads = (orderData.items as { id: string; name: string }[]).map((item) => ({
        id: item.id,
        name: item.name,
        url: "#",
      }));
    }

    return json({ success: true, downloads });

  } catch (err) {
    console.error("Unexpected error:", err);
    return json(
      { success: false, error: "เกิดข้อผิดพลาดภายใน กรุณาลองใหม่อีกครั้ง" },
      500
    );
  }
});
