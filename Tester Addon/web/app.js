/* MCSim dashboard — talks to the simulator over SSE + a small POST API. */
(function () {
  'use strict';

  var LEVELS = { trace: 5, debug: 10, event: 15, cmd: 15, chat: 18, info: 20, warn: 30, error: 40 };
  var logs = [];
  var state = null;
  var currentForm = null;
  var errorCount = 0;
  var sneaking = false;

  var $ = function (id) { return document.getElementById(id); };

  /* ------------------------------------------------------------ actions */

  function post(payload) {
    return fetch('/api/action', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }).then(function (r) { return r.json(); }).then(function (res) {
      if (!res.ok) pushLocal('error', 'dashboard', res.error);
      return res;
    }).catch(function (err) { pushLocal('error', 'dashboard', String(err)); });
  }

  function pushLocal(level, source, message) {
    onLog({ id: 'local' + Date.now(), tick: state ? state.tick : 0, level: level, source: source, message: message });
  }

  function player() { return $('playerSelect').value; }

  function playerPos() {
    if (!state) return { x: 0, y: 64, z: 0 };
    var p = state.world.players.filter(function (x) { return x.name === player(); })[0];
    return p ? p.location : { x: 0, y: 64, z: 0 };
  }

  function parsePos(text, fallbackOffsetY) {
    if (text && text.trim()) {
      var parts = text.split(',').map(function (s) { return Number(s.trim()); });
      if (parts.length === 3 && parts.every(function (n) { return isFinite(n); })) {
        return { x: parts[0], y: parts[1], z: parts[2] };
      }
    }
    var p = playerPos();
    return { x: Math.floor(p.x), y: Math.floor(p.y) + (fallbackOffsetY || 0), z: Math.floor(p.z) };
  }

  /* --------------------------------------------------------------- log */

  function onLog(rec) {
    logs.push(rec);
    if (logs.length > 4000) logs.splice(0, 1000);
    if (rec.level === 'error') {
      errorCount++;
      var pill = $('errPill');
      pill.textContent = errorCount + ' error';
      pill.classList.add('bad');
    }
    if (matchesFilter(rec)) appendLog(rec);
  }

  function matchesFilter(rec) {
    var min = LEVELS[$('logLevel').value] || 0;
    if ((LEVELS[rec.level] || 20) < min) return false;
    var q = $('logSearch').value.trim().toLowerCase();
    if (!q) return true;
    return (rec.source + ' ' + rec.message).toLowerCase().indexOf(q) >= 0;
  }

  function appendLog(rec) {
    var list = $('logList');
    var el = document.createElement('div');
    el.className = 'logLine lv-' + rec.level;
    el.innerHTML =
      '<span class="tk">t' + rec.tick + '</span>' +
      '<span class="lv">' + rec.level.toUpperCase() + '</span>' +
      '<span class="src">' + escapeHtml(rec.source) + '</span>' +
      '<span class="msg">' + escapeHtml(rec.message) + '</span>';
    list.appendChild(el);
    if (list.childNodes.length > 2000) list.removeChild(list.firstChild);
    if ($('autoScroll').checked) list.scrollTop = list.scrollHeight;
  }

  function redrawLogs() {
    var list = $('logList');
    list.innerHTML = '';
    logs.filter(matchesFilter).slice(-1500).forEach(appendLog);
  }

  function escapeHtml(s) {
    return String(s === undefined ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  /* ------------------------------------------------------------- phone */

  function chatLine(text, sys) {
    var layer = $('chatLayer');
    var div = document.createElement('div');
    if (sys) div.className = 'sys';
    div.textContent = text;
    layer.insertBefore(div, layer.firstChild);
    while (layer.childNodes.length > 12) layer.removeChild(layer.lastChild);
  }

  function onUi(msg) {
    if (msg.kind === 'message') { if (msg.player === player()) chatLine(msg.text); return; }
    if (msg.kind === 'broadcast') { chatLine(msg.text); return; }
    if (msg.kind === 'actionbar') { if (msg.player === player()) $('actionbar').textContent = msg.text; return; }
    if (msg.kind === 'title') {
      if (msg.player !== player()) return;
      $('titleLayer').innerHTML = '<div class="t">' + escapeHtml(msg.text) + '</div>' +
        (msg.subtitle ? '<div class="s">' + escapeHtml(msg.subtitle) + '</div>' : '');
      setTimeout(function () { $('titleLayer').innerHTML = ''; }, 4000);
      return;
    }
    if (msg.kind === 'form') { showForm(msg.form); return; }
    if (msg.kind === 'formClosed') { if (currentForm && currentForm.id === msg.id) hideForm(); return; }
  }

  function showForm(form) {
    if (form.player !== player()) { chatLine('[' + form.player + ' มีฟอร์มเปิดอยู่]', true); return; }
    currentForm = form;
    $('formOverlay').classList.remove('hidden');
    $('formTitle').textContent = form.title || '(ไม่มีหัวข้อ)';
    $('formBody').textContent = form.body || '';
    var box = $('formControls');
    box.innerHTML = '';

    if (form.kind === 'ActionFormData') {
      (form.buttons || []).forEach(function (b, i) {
        if (b.divider) { box.appendChild(document.createElement('hr')); return; }
        if (b.header || b.label) {
          var h = document.createElement('div');
          h.className = 'formHeader';
          h.textContent = b.header || b.label;
          box.appendChild(h);
          return;
        }
        var btn = document.createElement('button');
        btn.textContent = b.text;
        btn.onclick = function () { answer({ selection: i }); };
        box.appendChild(btn);
      });
    } else if (form.kind === 'MessageFormData') {
      [[form.button1, 0], [form.button2, 1]].forEach(function (pair) {
        if (!pair[0]) return;
        var btn = document.createElement('button');
        btn.textContent = pair[0];
        btn.onclick = function () { answer({ selection: pair[1] }); };
        box.appendChild(btn);
      });
    } else {
      var inputs = [];
      (form.controls || []).forEach(function (c) {
        var wrap = document.createElement('label');
        wrap.textContent = c.label || '';
        var input;
        if (c.type === 'toggle') {
          input = document.createElement('input');
          input.type = 'checkbox';
          input.checked = !!c.defaultValue;
          input.read = function () { return input.checked; };
        } else if (c.type === 'slider') {
          input = document.createElement('input');
          input.type = 'range';
          input.min = c.min; input.max = c.max; input.step = c.step || 1;
          input.value = c.defaultValue != null ? c.defaultValue : c.min;
          input.read = function () { return Number(input.value); };
        } else if (c.type === 'dropdown') {
          input = document.createElement('select');
          (c.options || []).forEach(function (o, i) {
            var opt = document.createElement('option');
            opt.value = String(i); opt.textContent = o;
            input.appendChild(opt);
          });
          input.value = String(c.defaultValueIndex || 0);
          input.read = function () { return Number(input.value); };
        } else if (c.type === 'textField') {
          input = document.createElement('input');
          input.type = 'text';
          input.placeholder = c.placeholderText || '';
          input.value = c.defaultValue || '';
          input.read = function () { return input.value; };
        } else {
          var h = document.createElement('div');
          h.className = 'formHeader';
          h.textContent = c.label || '';
          box.appendChild(h);
          return;
        }
        wrap.appendChild(input);
        box.appendChild(wrap);
        inputs.push(input);
      });
      var submit = document.createElement('button');
      submit.textContent = form.submitButton || 'ตกลง';
      submit.onclick = function () {
        answer({ formValues: inputs.map(function (i) { return i.read(); }) });
      };
      box.appendChild(submit);
    }
  }

  function answer(payload) {
    if (!currentForm) return;
    payload.type = 'respondForm';
    payload.formId = currentForm.id;
    post(payload);
    hideForm();
  }

  function hideForm() {
    currentForm = null;
    $('formOverlay').classList.add('hidden');
  }

  /* ------------------------------------------------------------- state */

  function onState(s) {
    state = s;
    $('tickPill').textContent = 'tick ' + s.tick;

    var sel = $('playerSelect');
    var names = s.world.players.map(function (p) { return p.name; });
    if (sel.options.length !== names.length || names.join() !== Array.prototype.map.call(sel.options, function (o) { return o.value; }).join()) {
      var keep = sel.value;
      sel.innerHTML = '';
      names.forEach(function (n) {
        var o = document.createElement('option');
        o.value = n; o.textContent = n;
        sel.appendChild(o);
      });
      if (names.indexOf(keep) >= 0) sel.value = keep;
    }

    var me = s.world.players.filter(function (p) { return p.name === player(); })[0];
    if (me) {
      $('hudPlayer').textContent = me.name + ' @ ' + Math.round(me.location.x) + ',' + Math.round(me.location.y) + ',' + Math.round(me.location.z);
      $('hudMode').textContent = me.gameMode;
      var hp = Math.max(0, Math.round(me.health || 0));
      $('hearts').innerHTML = '<span style="color:#ff5555">' + '♥'.repeat(Math.ceil(hp / 2)) + '</span>' +
        '<span style="color:#552222">' + '♥'.repeat(Math.max(0, Math.ceil(((me.maxHealth || 20) - hp) / 2))) + '</span>';
      renderHotbar(me);
    }
    renderTab();
  }

  function renderHotbar(me) {
    var bar = $('hotbar');
    bar.innerHTML = '';
    for (var i = 0; i < 9; i++) {
      var item = (me.inventory || []).filter(function (x) { return x.slot === i; })[0];
      var slot = document.createElement('div');
      slot.className = 'slot' + (i === me.selectedSlot ? ' sel' : '');
      if (item) {
        slot.innerHTML = escapeHtml(shortId(item.typeId)) + (item.amount > 1 ? '<span class="n">' + item.amount + '</span>' : '');
        slot.title = item.typeId + ' x' + item.amount;
      }
      bar.appendChild(slot);
    }
  }

  function shortId(id) {
    var n = String(id).split(':').pop().replace(/_/g, ' ');
    return n.length > 8 ? n.slice(0, 8) : n;
  }

  var activeTab = 'players';

  function renderTab() {
    var body = $('tabBody');
    if (!state) { body.innerHTML = '<div class="empty">รอข้อมูล…</div>'; return; }

    if (activeTab === 'players') {
      body.innerHTML = table(['ชื่อ', 'โหมด', 'HP', 'พิกัด', 'tags'],
        state.world.players.map(function (p) {
          return [p.name, p.gameMode, Math.round(p.health) + '/' + p.maxHealth,
            Math.round(p.location.x) + ',' + Math.round(p.location.y) + ',' + Math.round(p.location.z),
            (p.tags || []).join(', ') || '-'];
        }));
    } else if (activeTab === 'entities') {
      body.innerHTML = table(['id', 'ชนิด', 'HP', 'พิกัด', 'tags'],
        state.world.entities.map(function (e) {
          return [e.id, e.typeId, Math.round(e.health) + '/' + e.maxHealth,
            Math.round(e.location.x) + ',' + Math.round(e.location.y) + ',' + Math.round(e.location.z),
            (e.tags || []).join(', ') || '-'];
        }));
    } else if (activeTab === 'events') {
      var rows = state.events.map(function (e) { return [e.event, String(e.subscribers)]; });
      body.innerHTML = rows.length
        ? table(['event', 'จำนวน handler'], rows)
        : '<div class="empty">สคริปต์ยังไม่ได้ subscribe event ใด ๆ</div>';
    } else {
      var w = state.world;
      var html = '<div class="kv">เวลา <b>' + w.time + '</b> · วัน <b>' + w.day + '</b> · อากาศ <b>' + w.weather +
        '</b> · เอนทิตี <b>' + w.entityCount + '</b></div>';
      html += '<div class="kv" style="margin-top:6px">คำสั่งที่แอดออนลงทะเบียน: <b>' +
        (state.customCommands.length ? state.customCommands.join(', ') : '-') + '</b></div>';
      html += '<div class="kv" style="margin-top:6px">นิยามในแพ็ก — item <b>' + state.registry.items.length +
        '</b>, block <b>' + state.registry.blocks.length + '</b>, entity <b>' + state.registry.entities.length + '</b></div>';
      var dp = Object.keys(w.dynamicProperties || {});
      html += '<h4 style="color:var(--muted);margin:10px 0 4px">world dynamic properties</h4>';
      html += dp.length ? table(['key', 'value'], dp.map(function (k) { return [k, JSON.stringify(w.dynamicProperties[k])]; }))
        : '<div class="empty">ไม่มี</div>';
      html += '<h4 style="color:var(--muted);margin:10px 0 4px">scoreboard</h4>';
      html += w.scoreboard.length
        ? table(['objective', 'คะแนน'], w.scoreboard.map(function (o) { return [o.id, JSON.stringify(o.scores)]; }))
        : '<div class="empty">ไม่มี</div>';
      body.innerHTML = html;
    }
  }

  function table(headers, rows) {
    if (!rows.length) return '<div class="empty">ไม่มีข้อมูล</div>';
    return '<table><tr>' + headers.map(function (h) { return '<th>' + escapeHtml(h) + '</th>'; }).join('') + '</tr>' +
      rows.map(function (r) {
        return '<tr>' + r.map(function (c) { return '<td>' + escapeHtml(c) + '</td>'; }).join('') + '</tr>';
      }).join('') + '</table>';
  }

  /* --------------------------------------------------------------- wire */

  function connect() {
    var es = new EventSource('/api/stream');
    es.addEventListener('open', function () { $('connPill').textContent = 'เชื่อมต่อแล้ว'; });
    es.addEventListener('log', function (e) { onLog(JSON.parse(e.data)); });
    es.addEventListener('ui', function (e) { onUi(JSON.parse(e.data)); });
    es.addEventListener('state', function (e) { onState(JSON.parse(e.data)); });
    es.addEventListener('tick', function (e) { $('tickPill').textContent = 'tick ' + JSON.parse(e.data).tick; });
    es.onerror = function () { $('connPill').textContent = 'หลุดการเชื่อมต่อ — กำลังต่อใหม่'; };
    setInterval(function () {
      fetch('/api/state').then(function (r) { return r.json(); }).then(onState).catch(function () {});
    }, 2000);
  }

  function bind() {
    $('btnChat').onclick = function () {
      var v = $('chatInput').value;
      if (!v) return;
      chatLine('<' + player() + '> ' + v);
      post({ type: 'chat', player: player(), message: v });
      $('chatInput').value = '';
    };
    $('chatInput').onkeydown = function (e) { if (e.key === 'Enter') $('btnChat').click(); };

    $('btnCmd').onclick = function () {
      var v = $('cmdInput').value;
      if (!v) return;
      post({ type: 'command', player: player(), command: v });
      $('cmdInput').value = '';
    };
    $('cmdInput').onkeydown = function (e) { if (e.key === 'Enter') $('btnCmd').click(); };

    $('btnScriptEvent').onclick = function () {
      post({ type: 'scriptEvent', player: player(), id: $('seId').value, message: $('seMsg').value });
    };

    $('btnGive').onclick = function () { post({ type: 'giveItem', player: player(), item: $('itemId').value || 'minecraft:stick' }); };
    $('btnHold').onclick = function () { post({ type: 'setHeldItem', player: player(), item: $('itemId').value || 'minecraft:stick' }); };

    $('btnUse').onclick = function () { post({ type: 'useItem', player: player() }); };
    $('btnBreak').onclick = function () { post({ type: 'breakBlock', player: player(), location: parsePos('', -1) }); };
    $('btnPlace').onclick = function () {
      post({ type: 'placeBlock', player: player(), location: parsePos('', 0), block: $('blockId').value || 'minecraft:stone' });
    };
    $('btnSneak').onclick = function () {
      sneaking = !sneaking;
      $('btnSneak').classList.toggle('on', sneaking);
      post({ type: 'sneak', player: player(), value: sneaking });
    };

    $('btnBreakAt').onclick = function () { post({ type: 'breakBlock', player: player(), location: parsePos($('blockPos').value, -1) }); };
    $('btnPlaceAt').onclick = function () {
      post({ type: 'placeBlock', player: player(), location: parsePos($('blockPos').value, 0), block: $('blockId').value || 'minecraft:stone' });
    };

    $('btnSpawn').onclick = function () {
      post({ type: 'spawnEntity', entity: $('entityId').value || 'minecraft:zombie', location: parsePos('', 0) });
    };
    $('btnAttack').onclick = function () {
      post({ type: 'attack', player: player(), target: $('entityId').value || 'minecraft:zombie' });
    };

    document.querySelectorAll('[data-move]').forEach(function (btn) {
      btn.onclick = function () {
        var d = btn.getAttribute('data-move').split(',').map(Number);
        var p = playerPos();
        post({ type: 'move', player: player(), location: { x: p.x + d[0], y: p.y + d[1], z: p.z + d[2] } });
      };
    });

    $('formCancel').onclick = function () { answer({ canceled: true }); };

    $('btnStep').onclick = function () { post({ type: 'step' }); };
    $('btnPause').onclick = function () { post({ type: 'pause' }); };
    $('btnResume').onclick = function () { post({ type: 'resume' }); };

    $('logLevel').onchange = redrawLogs;
    $('logSearch').oninput = redrawLogs;
    $('btnClear').onclick = function () { logs = []; $('logList').innerHTML = ''; };
    $('btnDownload').onclick = function () {
      var blob = new Blob([logs.map(function (r) { return JSON.stringify(r); }).join('\n')], { type: 'application/x-ndjson' });
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'mcsim-log.jsonl';
      a.click();
    };

    document.querySelectorAll('.tab').forEach(function (tab) {
      tab.onclick = function () {
        document.querySelectorAll('.tab').forEach(function (t) { t.classList.remove('active'); });
        tab.classList.add('active');
        activeTab = tab.getAttribute('data-tab');
        renderTab();
      };
    });

    $('playerSelect').onchange = function () { renderTab(); };
  }

  bind();
  connect();
})();
