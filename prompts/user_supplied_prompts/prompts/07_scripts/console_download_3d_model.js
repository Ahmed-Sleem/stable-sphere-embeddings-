(async () => {
  const TAG = '%c[3D-DL]', sty = 'color:#0a0;font-weight:bold';
  const log = (...a) => console.log(TAG, sty, ...a);

  // ---------- 1) Find scene ----------
  const isScene = o => { try { return o && o.isScene === true && typeof o.traverse === 'function'; } catch { return false; } };
  let scene = isScene(window.__scene) ? window.__scene : null;
  if (!scene) {
    const seen = new WeakSet(), found = new Set();
    const search = (root, maxDepth, budget) => {
      const q = [[root, 0]]; let n = 0;
      while (q.length && n < budget) {
        const [o, d] = q.shift(); n++;
        if (!o || (typeof o !== 'object' && typeof o !== 'function') || seen.has(o)) continue;
        seen.add(o);
        if (isScene(o)) { found.add(o); continue; }
        if (d >= maxDepth) continue;
        let keys = []; try { keys = Reflect.ownKeys(o); } catch { continue; }
        for (const k of keys) {
          let ds; try { ds = Object.getOwnPropertyDescriptor(o, k); } catch { continue; }
          if (ds && 'value' in ds) q.push([ds.value, d + 1]);
        }
      }
    };
    search(window, 4, 150000);
    document.querySelectorAll('*').forEach(el => search(el, 10, 30000));
    const cnt = s => { let c = 0; s.traverse(o => { if (o.isMesh) c++; }); return c; };
    scene = [...found].sort((a, b) => cnt(b) - cnt(a))[0];
  }
  if (!scene) return console.warn(TAG, sty, 'No three.js scene found.');
  window.__scene = scene;
  scene.updateMatrixWorld(true);

  // ---------- 2) Texture -> PNG ----------
  const texFiles = new Map(); // texture -> filename
  const files = [];
  let texIdx = 0;
  async function texName(tex) {
    if (!tex) return null;
    if (texFiles.has(tex)) return texFiles.get(tex);
    let name = null;
    try {
      const img = tex.image || (tex.source && tex.source.data);
      const w = img && (img.width || img.naturalWidth || img.videoWidth);
      const h = img && (img.height || img.naturalHeight || img.videoHeight);
      if (w && h) {
        const c = document.createElement('canvas'); c.width = w; c.height = h;
        const ctx = c.getContext('2d');
        if (tex.flipY === false) { ctx.translate(0, h); ctx.scale(1, -1); } // glTF-style UVs -> OBJ-style
        ctx.drawImage(img, 0, 0, w, h);
        const blob = await new Promise(r => c.toBlob(r, 'image/png'));
        if (blob) {
          name = `tex_${texIdx++}.png`;
          files.push({ name, data: new Uint8Array(await blob.arrayBuffer()) });
        }
      }
    } catch (e) { console.warn(TAG, sty, 'Texture skipped (CORS/compressed?):', e.message); }
    texFiles.set(tex, name);
    return name;
  }

  // ---------- 3) Build OBJ + MTL ----------
  const mtlNames = new Map(); let mtlCount = 0, mtl = '';
  const f6 = n => (+n).toFixed(6);
  async function matName(m) {
    if (mtlNames.has(m)) return mtlNames.get(m);
    const name = ((m.name || 'mat').replace(/[^\w\-]/g, '_')) + '_' + (mtlCount++);
    mtlNames.set(m, name);
    const col = m.color || { r: 1, g: 1, b: 1 };
    mtl += `newmtl ${name}\nKd ${f6(col.r)} ${f6(col.g)} ${f6(col.b)}\nKa 1 1 1\nKs 0.2 0.2 0.2\nNs 50\n`;
    if (m.opacity < 1) mtl += `d ${f6(m.opacity)}\n`;
    if (m.emissive && (m.emissive.r || m.emissive.g || m.emissive.b))
      mtl += `Ke ${f6(m.emissive.r)} ${f6(m.emissive.g)} ${f6(m.emissive.b)}\n`;
    const add = async (key, tex) => { const n = await texName(tex); if (n) mtl += `${key} ${n}\n`; };
    await add('map_Kd', m.map);
    await add('map_Bump', m.normalMap || m.bumpMap);
    await add('map_Ke', m.emissiveMap);
    await add('map_d', m.alphaMap);
    await add('map_Pr', m.roughnessMap);
    await add('map_Pm', m.metalnessMap);
    await add('map_ao', m.aoMap);
    mtl += '\n';
    return name;
  }

  let obj = 'mtllib model.mtl\n', vO = 1, tO = 1, nO = 1, idx = 0;
  const meshes = [];
  scene.traverse(o => { if (o.isMesh && o.visible && o.geometry && o.geometry.attributes.position) meshes.push(o); });

  for (const m of meshes) {
    const g = m.geometry, pos = g.attributes.position, uv = g.attributes.uv, nor = g.attributes.normal;
    const e = m.matrixWorld.elements;
    const [a, b, c, d, ee, f, gg, h, i] = [e[0], e[4], e[8], e[1], e[5], e[9], e[2], e[6], e[10]];
    // cofactor matrix = normal matrix (up to scale)
    const C = [ee*i - f*h, f*gg - d*i, d*h - ee*gg,  c*h - b*i, a*i - c*gg, b*gg - a*h,  b*f - c*ee, c*d - a*f, a*ee - b*d];

    obj += `o mesh_${idx++}\n`;
    for (let k = 0; k < pos.count; k++) {
      const x = pos.getX(k), y = pos.getY(k), z = pos.getZ(k);
      obj += `v ${f6(e[0]*x + e[4]*y + e[8]*z + e[12])} ${f6(e[1]*x + e[5]*y + e[9]*z + e[13])} ${f6(e[2]*x + e[6]*y + e[10]*z + e[14])}\n`;
    }
    if (uv) for (let k = 0; k < uv.count; k++) obj += `vt ${f6(uv.getX(k))} ${f6(uv.getY(k))}\n`;
    if (nor) for (let k = 0; k < nor.count; k++) {
      const x = nor.getX(k), y = nor.getY(k), z = nor.getZ(k);
      let nx = C[0]*x + C[1]*y + C[2]*z, ny = C[3]*x + C[4]*y + C[5]*z, nz = C[6]*x + C[7]*y + C[8]*z;
      const l = Math.hypot(nx, ny, nz) || 1;
      obj += `vn ${f6(nx/l)} ${f6(ny/l)} ${f6(nz/l)}\n`;
    }

    const ix = g.index, total = ix ? ix.count : pos.count;
    const mats = Array.isArray(m.material) ? m.material : [m.material];
    const groups = (Array.isArray(m.material) && g.groups.length) ? g.groups : [{ start: 0, count: total, materialIndex: 0 }];
    for (const gr of groups) {
      const mat = mats[gr.materialIndex] || mats[0];
      if (mat) obj += `usemtl ${await matName(mat)}\n`;
      const end = Math.min(gr.start + gr.count, total);
      for (let k = gr.start; k + 2 < end; k += 3) {
        const t = [0, 1, 2].map(j => (ix ? ix.getX(k + j) : k + j));
        obj += 'f ' + t.map(v => {
          const vi = v + vO, ti = v + tO, ni = v + nO;
          return uv && nor ? `${vi}/${ti}/${ni}` : uv ? `${vi}/${ti}` : nor ? `${vi}//${ni}` : `${vi}`;
        }).join(' ') + '\n';
      }
    }
    vO += pos.count; if (uv) tO += uv.count; if (nor) nO += nor.count;
  }

  const enc = new TextEncoder();
  files.unshift({ name: 'model.obj', data: enc.encode(obj) }, { name: 'model.mtl', data: enc.encode(mtl) });

  // ---------- 4) ZIP (store, no compression) ----------
  const tbl = new Uint32Array(256);
  for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; tbl[n] = c >>> 0; }
  const crc32 = d => { let c = 0xFFFFFFFF; for (let n = 0; n < d.length; n++) c = tbl[(c ^ d[n]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; };
  const u16 = v => [v & 255, (v >> 8) & 255];
  const u32 = v => [v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >>> 24) & 255];
  const chunks = [], central = []; let offset = 0, cenSize = 0;
  for (const f of files) {
    const nb = enc.encode(f.name), crc = crc32(f.data), sz = f.data.length;
    const loc = Uint8Array.from([0x50,0x4b,3,4, ...u16(20), ...u16(0x0800), ...u16(0), ...u16(0), ...u16(33), ...u32(crc), ...u32(sz), ...u32(sz), ...u16(nb.length), ...u16(0)]);
    chunks.push(loc, nb, f.data);
    const cen = Uint8Array.from([0x50,0x4b,1,2, ...u16(20), ...u16(20), ...u16(0x0800), ...u16(0), ...u16(0), ...u16(33), ...u32(crc), ...u32(sz), ...u32(sz), ...u16(nb.length), ...u16(0), ...u16(0), ...u16(0), ...u16(0), ...u32(0), ...u32(offset)]);
    central.push(cen, nb); cenSize += cen.length + nb.length;
    offset += loc.length + nb.length + sz;
  }
  const eocd = Uint8Array.from([0x50,0x4b,5,6, 0,0,0,0, ...u16(files.length), ...u16(files.length), ...u32(cenSize), ...u32(offset), ...u16(0)]);
  const url = URL.createObjectURL(new Blob([...chunks, ...central, eocd], { type: 'application/zip' }));
  const link = document.createElement('a');
  link.href = url; link.download = 'model.zip';
  document.body.appendChild(link); link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
  log(`Done: ${meshes.length} meshes, ${mtlCount} materials, ${texIdx} textures`);
})();