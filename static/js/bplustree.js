/* ==========================================================================
   Interactive B+-Tree Visualizer (Elmasri & Navathe — Chapter 17, Sec 17.3.2)
   Supports: Insert with live leaf/internal splits, Point Search path trace,
             Range Scan traversing linked leaf pointers (->), Order p = 3 / 4.
   ========================================================================== */
(function () {
  "use strict";

  const stage = document.getElementById("btreeStage");
  if (!stage) return;

  const logBox = document.getElementById("btreeLog");
  const ioCounter = document.getElementById("btreeIoCount");
  const heightEl = document.getElementById("btreeHeight");
  const orderSelect = document.getElementById("btreeOrder");
  const keyInput = document.getElementById("btreeKeyInput");
  const insertBtn = document.getElementById("btreeInsertBtn");
  const searchBtn = document.getElementById("btreeSearchBtn");
  const rangeBtn = document.getElementById("btreeRangeBtn");
  const resetBtn = document.getElementById("btreeResetBtn");
  const randomBtn = document.getElementById("btreeRandomBtn");

  let nodeIdSeq = 1;

  class BPlusNode {
    constructor(isLeaf = true) {
      this.id = nodeIdSeq++;
      this.isLeaf = isLeaf;
      this.keys = [];
      this.children = []; // internal nodes only
      this.next = null; // leaf linked list pointer
    }
  }

  class BPlusTree {
    constructor(order = 4) {
      this.order = order; // max children (max keys = order - 1)
      this.root = new BPlusNode(true);
    }

    get maxKeys() {
      return this.order - 1;
    }

    insert(key) {
      const logs = [];
      const res = this._insertInternal(this.root, key, logs);
      if (res) {
        const newRoot = new BPlusNode(false);
        newRoot.keys = [res.promotedKey];
        newRoot.children = [this.root, res.rightNode];
        this.root = newRoot;
        logs.push(`Tạo Root mới với khóa dẫn đường [${res.promotedKey}] (tăng chiều cao cây).`);
      }
      return logs;
    }

    _insertInternal(node, key, logs) {
      if (node.isLeaf) {
        if (node.keys.includes(key)) {
          logs.push(`Khóa ${key} đã tồn tại trong nút lá.`);
          return null;
        }
        node.keys.push(key);
        node.keys.sort((a, b) => a - b);
        logs.push(`Chèn khóa ${key} vào nút lá [${node.keys.join(", ")}].`);

        if (node.keys.length > this.maxKeys) {
          const mid = Math.ceil(node.keys.length / 2);
          const right = new BPlusNode(true);
          right.keys = node.keys.slice(mid);
          node.keys = node.keys.slice(0, mid);
          right.next = node.next;
          node.next = right;
          const promotedKey = right.keys[0]; // B+-Tree: COPY up to parent, keep in leaf
          logs.push(
            `Tràn nút lá (> ${this.maxKeys} khóa) -> Tách thành [${node.keys.join(", ")}] → [${right.keys.join(", ")}], sao chép khóa ${promotedKey} lên nút cha.`
          );
          return { promotedKey, rightNode: right };
        }
        return null;
      }

      // Find child index
      let idx = 0;
      while (idx < node.keys.length && key >= node.keys[idx]) {
        idx++;
      }
      const split = this._insertInternal(node.children[idx], key, logs);
      if (!split) return null;

      node.keys.splice(idx, 0, split.promotedKey);
      node.children.splice(idx + 1, 0, split.rightNode);

      if (node.keys.length > this.maxKeys) {
        const mid = Math.floor(node.keys.length / 2);
        const promotedKey = node.keys[mid]; // Internal node: PUSH up
        const right = new BPlusNode(false);
        right.keys = node.keys.slice(mid + 1);
        right.children = node.children.slice(mid + 1);
        node.keys = node.keys.slice(0, mid);
        node.children = node.children.slice(0, mid + 1);
        logs.push(`Tràn nút trong -> Tách nút và đẩy khóa ${promotedKey} lên cấp trên.`);
        return { promotedKey, rightNode: right };
      }
      return null;
    }

    searchPath(key) {
      const path = [];
      let curr = this.root;
      while (curr) {
        path.push(curr.id);
        if (curr.isLeaf) {
          const found = curr.keys.includes(key);
          return { path, found, leaf: curr };
        }
        let idx = 0;
        while (idx < curr.keys.length && key >= curr.keys[idx]) {
          idx++;
        }
        curr = curr.children[idx];
      }
      return { path, found: false, leaf: null };
    }

    rangeScan(low, high) {
      const path = [];
      const hits = [];
      let curr = this.root;
      while (curr && !curr.isLeaf) {
        path.push(curr.id);
        let idx = 0;
        while (idx < curr.keys.length && low >= curr.keys[idx]) {
          idx++;
        }
        curr = curr.children[idx];
      }
      let leafHops = 0;
      while (curr) {
        path.push(curr.id);
        leafHops++;
        for (const k of curr.keys) {
          if (k >= low && k <= high) hits.push(k);
        }
        if (curr.keys.length && curr.keys[curr.keys.length - 1] >= high) break;
        curr = curr.next;
      }
      return { path, hits, leafHops };
    }

    getLevels() {
      const levels = [];
      let queue = [this.root];
      while (queue.length) {
        levels.push(queue);
        const next = [];
        for (const n of queue) {
          if (!n.isLeaf) next.push(...n.children);
        }
        queue = next;
      }
      return levels;
    }
  }

  let tree = new BPlusTree(4);

  function appendLog(lines) {
    if (!logBox) return;
    lines.forEach((line) => {
      const div = document.createElement("div");
      div.className = "btree-log-entry";
      div.textContent = `› ${line}`;
      logBox.prepend(div);
    });
  }

  function renderTree(activeNodeIds = new Set(), hitKeys = new Set(), foundNodeId = null) {
    const levels = tree.getLevels();
    stage.innerHTML = "";
    if (heightEl) heightEl.textContent = `${levels.length} mức`;

    levels.forEach((nodes, idx) => {
      const row = document.createElement("div");
      row.className = "btree-level";

      const tag = document.createElement("span");
      tag.className = "btree-level-tag";
      if (idx === 0 && levels.length === 1) tag.textContent = "Root / Leaf";
      else if (idx === 0) tag.textContent = "Root (Mức 0)";
      else if (idx === levels.length - 1) tag.textContent = "Leaf Blocks (→)";
      else tag.textContent = `Internal (Mức ${idx})`;
      row.appendChild(tag);

      nodes.forEach((node, nIdx) => {
        const el = document.createElement("div");
        el.className = "btree-node";
        if (node.isLeaf) el.classList.add("is-leaf");
        if (activeNodeIds.has(node.id)) el.classList.add("is-active");
        if (foundNodeId === node.id) el.classList.add("is-found");

        if (!node.keys.length) {
          const empty = document.createElement("span");
          empty.className = "btree-key";
          empty.textContent = "∅";
          el.appendChild(empty);
        } else {
          node.keys.forEach((k) => {
            const kEl = document.createElement("span");
            kEl.className = "btree-key";
            if (node.isLeaf && hitKeys.has(k)) kEl.classList.add("is-hit");
            kEl.textContent = String(k);
            el.appendChild(kEl);
          });
        }
        row.appendChild(el);

        if (node.isLeaf && nIdx < nodes.length - 1) {
          const arrow = document.createElement("span");
          arrow.className = "btree-leaf-arrow";
          arrow.title = "Con trỏ tuần tự giữa các Leaf Blocks (hỗ trợ Range Scan)";
          arrow.textContent = "→";
          row.appendChild(arrow);
        }
      });

      stage.appendChild(row);
    });
  }

  function seedDefaultTree() {
    const ord = parseInt(orderSelect ? orderSelect.value : "4", 10) || 4;
    tree = new BPlusTree(ord);
    if (logBox) logBox.innerHTML = "";
    const initialKeys = [10, 20, 30, 40, 50, 15, 25, 35, 45, 55, 60];
    initialKeys.forEach((k) => tree.insert(k));
    if (ioCounter) ioCounter.textContent = `${tree.getLevels().length} block`;
    appendLog([
      `Khởi tạo B+-Tree bậc p = ${ord} với ${initialKeys.length} khóa mẫu: [${initialKeys.join(", ")}].`,
    ]);
    renderTree();
  }

  function readKeyInput() {
    const val = parseInt(keyInput ? keyInput.value : "", 10);
    return Number.isFinite(val) ? val : null;
  }

  if (insertBtn) {
    insertBtn.addEventListener("click", () => {
      const k = readKeyInput();
      if (k === null) {
        appendLog(["Vui lòng nhập một số nguyên hợp lệ (VD: 28)."]);
        return;
      }
      const logs = tree.insert(k);
      const { path, leaf } = tree.searchPath(k);
      if (ioCounter) ioCounter.textContent = `${path.length} block`;
      appendLog(logs);
      renderTree(new Set(path), new Set([k]), leaf ? leaf.id : null);
      if (keyInput) keyInput.value = "";
    });
  }

  if (searchBtn) {
    searchBtn.addEventListener("click", () => {
      const k = readKeyInput();
      if (k === null) {
        appendLog(["Vui lòng nhập khóa cần tìm kiếm (VD: 35)."]);
        return;
      }
      const { path, found, leaf } = tree.searchPath(k);
      if (ioCounter) ioCounter.textContent = `${path.length} block đọc`;
      appendLog([
        found
          ? `Tìm thấy khóa ${k} sau ${path.length} lần đọc block (Root → Leaf).`
          : `Không tìm thấy khóa ${k} sau ${path.length} lần đọc block.`,
      ]);
      renderTree(new Set(path), found ? new Set([k]) : new Set(), found && leaf ? leaf.id : null);
    });
  }

  if (rangeBtn) {
    rangeBtn.addEventListener("click", () => {
      const low = 20;
      const high = 48;
      const { path, hits, leafHops } = tree.rangeScan(low, high);
      if (ioCounter) ioCounter.textContent = `${path.length} block (${leafHops} lá)`;
      appendLog([
        `Range Scan [${low}..${high}]: Đi xuống nút lá đầu tiên rồi trượt ngang qua ${leafHops} Leaf Block bằng con trỏ '→' -> Kết quả: [${hits.join(", ")}].`,
      ]);
      renderTree(new Set(path), new Set(hits), null);
    });
  }

  if (randomBtn) {
    randomBtn.addEventListener("click", () => {
      const rand = Math.floor(Math.random() * 90) + 5;
      const logs = tree.insert(rand);
      const { path, leaf } = tree.searchPath(rand);
      if (ioCounter) ioCounter.textContent = `${path.length} block`;
      appendLog(logs);
      renderTree(new Set(path), new Set([rand]), leaf ? leaf.id : null);
    });
  }

  if (resetBtn) resetBtn.addEventListener("click", seedDefaultTree);
  if (orderSelect) orderSelect.addEventListener("change", seedDefaultTree);

  seedDefaultTree();
})();
