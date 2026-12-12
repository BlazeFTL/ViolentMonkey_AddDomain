#!/usr/bin/env python3
"""
Greasy Fork publishing for the Violentmonkey fork. Run after the other patches, from the repo root:

    python3 apply_patches_addmatch.py && python3 apply_patches_material.py \\
      && python3 apply_patches_popup.py && python3 apply_patches_editor.py \\
      && python3 apply_patches_greasyfork.py [repo_root]

Adds a "Publish to Greasy Fork" button to every script card in the dashboard. It opens a dialog that:
  - checks the userscript header against Greasy Fork's rules and can fix it (@name, @description, @version,
    @namespace, @license, "// @key" spacing, header on the first line),
  - finds the script on your Greasy Fork account (saved link, install URL, exact name, similar name),
  - asks before updating, and shows name / version mismatches with a one-tap fix,
  - posts through Greasy Fork's official prefill form in a new tab, using your own login.
"""
import sys
from pathlib import Path

PATCHES = [
    (
        'src/background/index.js',
        r"""import './utils/tester';
import './utils/update';
""",
        r"""import './utils/tester';
import './utils/greasyfork';
import './utils/update';
""",
    ),
    (
        'src/options/views/tab-installed/script-item.vue',
        r"""import IconIncognitoOff from '~icons/mdi/incognito-off';
""",
        r"""import IconIncognitoOff from '~icons/mdi/incognito-off';
import IconPublish from '~icons/tabler/upload';
import openGfPublish from './gf-publish-open';
""",
    ),
    (
        'src/options/views/tab-installed/script-item.vue',
        r"""            <a class="btn-ghost" :tabIndex @click="onAddMatchToggle">
              <icon name="plus"></icon>
            </a>
          </tooltip>
""",
        r"""            <a class="btn-ghost" :tabIndex @click="onAddMatchToggle">
              <icon name="plus"></icon>
            </a>
          </tooltip>
          <tooltip content="Publish to Greasy Fork" align="start">
            <a class="btn-ghost" :tabIndex @click="openGfPublish(script)">
              <IconPublish class="icon"/>
            </a>
          </tooltip>
""",
    ),
    (
        'src/options/views/tab-installed/index.vue',
        r"""'--num-icons': 6.5 + store.incognito - viewTable,""",
        r"""'--num-icons': 8.5 + store.incognito - viewTable,""",
    ),
]

NEW_FILES = {
    'src/common/greasyfork.js': r"""export const GF_ORIGIN = 'https://greasyfork.org';
export const GF_BASE = `${GF_ORIGIN}/en`;
export const GF_MAX_SIZE = 2 * 1024 * 1024;
export const GF_LICENSES = [
  'MIT',
  'GPL-3.0-only',
  'GPL-3.0-or-later',
  'Apache-2.0',
  'MPL-2.0',
  'BSD-3-Clause',
  'ISC',
  'Unlicense',
  'CC-BY-NC-SA-4.0',
];
const START = '// ==UserScript==';
const END = '// ==/UserScript==';
const START_RE = /^\s*\/\/\s*==UserScript==\s*$/;
const END_RE = /^\s*\/\/\s*==\/UserScript==\s*$/;
const META_RE = /^\s*\/\/\s*@(\S+)(\s.*|)$/;
const GLUED_RE = /^\s*\/\/@/;
const FIX_KEYS = ['name', 'namespace', 'version', 'description', 'license'];

const toLines = code => `${code}`.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n').split('\n');

function findBlock(lines) {
  const start = lines.findIndex(line => START_RE.test(line));
  if (start < 0) return null;
  const end = lines.findIndex((line, i) => i > start && END_RE.test(line));
  return end > start ? { start, end } : null;
}

const oneLine = str => `${str ?? ''}`.replace(/\s*\n\s*/g, ' ').trim();

export function parseHeader(code) {
  const lines = toLines(code);
  const block = findBlock(lines);
  const meta = Object.create(null);
  if (block) {
    for (let i = block.start + 1; i < block.end; i += 1) {
      const m = META_RE.exec(lines[i]);
      if (m) (meta[m[1]] || (meta[m[1]] = [])).push(m[2].trim());
    }
  }
  return { block, meta };
}

export function getMeta(code, key) {
  return parseHeader(code).meta[key]?.[0] || '';
}

/** Mirrors the checks Greasy Fork does when a script is posted. */
export function checkHeader(code) {
  const text = `${code}`;
  const lines = toLines(text);
  const { block, meta } = parseHeader(text);
  const issues = [];
  const add = (id, level, msg, fixable = true) => issues.push({ id, level, msg, fixable });
  if (!block) {
    add('block', 'error', 'Missing // ==UserScript== header');
    return issues;
  }
  if (!text.startsWith(`${START}\n`) && !text.startsWith(`${START}\r\n`)) {
    add('top', 'error', 'Header must be the very first line');
  }
  if (lines.slice(block.start, block.end).some(line => GLUED_RE.test(line))) {
    add('spacing', 'error', 'Use "// @key", not "//@key"');
  }
  if (!meta.name?.[0]) add('name', 'error', 'Missing @name');
  if (!meta.description?.[0]) add('description', 'error', 'Missing @description');
  if (!meta.version?.[0]) add('version', 'error', 'Missing @version');
  if (!meta.namespace?.[0]) add('namespace', 'error', 'Missing @namespace');
  if (!meta.match?.length && !meta.include?.length && !meta.library) {
    add('match', 'error', 'Needs @match or @include', false);
  }
  if (!meta.license?.[0]) add('license', 'warn', 'No @license (all rights reserved)');
  if ((meta.name?.[0] || '').length > 100) add('nameLen', 'warn', '@name is over 100 characters', false);
  if ((meta.description?.[0] || '').length > 500) {
    add('descLen', 'warn', '@description is over 500 characters', false);
  }
  if (lines.some(line => line.length > 5000 && line.includes('function'))) {
    add('minified', 'warn', 'Looks minified; Greasy Fork rejects that', false);
  }
  if (new TextEncoder().encode(text).length > GF_MAX_SIZE) {
    add('size', 'error', 'Code is over 2 MB', false);
  }
  return issues;
}

const hasKey = (line, key) => {
  const m = META_RE.exec(line);
  return !!m && m[1] === key;
};

/** Width of the `// @key   ` column used by the header, so added lines line up with it. */
function getColumnWidth(lines) {
  const found = lines.map(line => /^(\s*\/\/ @\S+\s+)\S/.exec(line)).find(Boolean);
  return found ? found[1].length : 15;
}

const makeLine = (width, key, value) => `${`// @${key}`.padEnd(width - 1)} ${value}`;

/** Adds missing keys, normalizes `//@key`, and moves the header to the first line. Never overwrites. */
export function fixHeader(code, values = {}) {
  let lines = toLines(code);
  let block = findBlock(lines);
  if (!block) {
    lines = [START, END, '', ...lines];
    block = { start: 0, end: 1 };
  }
  const head = lines.slice(block.start, block.end + 1)
    .map(line => line.replace(/^\s*\/\/\s*@/, '// @'));
  head[0] = START;
  head[head.length - 1] = END;
  const before = lines.slice(0, block.start);
  const after = lines.slice(block.end + 1);
  const rest = before.some(line => line.trim()) ? [...before, '', ...after] : after;
  const width = getColumnWidth(head);
  let at = 1;
  FIX_KEYS.forEach(key => {
    const value = oneLine(values[key]);
    const i = head.findIndex(line => hasKey(line, key));
    if (i < 0) {
      if (value) {
        head.splice(at, 0, makeLine(width, key, value));
        at += 1;
      }
    } else {
      if (value && !META_RE.exec(head[i])[2].trim()) head[i] = makeLine(width, key, value);
      at = i + 1;
    }
  });
  return [...head, ...rest].join('\n');
}

/** Replaces the first `@key` line in the header, or inserts one before the end of the header. */
export function setMeta(code, key, value) {
  const lines = toLines(code);
  const block = findBlock(lines);
  if (!block) return code;
  const text = oneLine(value);
  const i = lines.findIndex((line, j) => j > block.start && j < block.end && hasKey(line, key));
  if (i >= 0) {
    const m = /^(\s*\/\/\s*@\S+\s+)/.exec(lines[i]);
    lines[i] = `${m ? m[1] : `// @${key} `}${text}`;
  } else {
    const width = getColumnWidth(lines.slice(block.start, block.end));
    lines.splice(block.end, 0, makeLine(width, key, text));
  }
  return lines.join('\n');
}

/** Port of Greasy Fork's version comparison (Mozilla toolkit version format). */
function splitVersion(str) {
  const parts = `${str}`.split('.');
  if (parts.length > 4) parts.splice(3, parts.length, parts.slice(3).join('.'));
  while (parts.length < 4) parts.push('0');
  return parts.flatMap(splitVersionPart);
}

const isDigit = ch => ch >= '0' && ch <= '9';

/** Scans `-?\d*` + `[^\d-]*` + `-?\d*` + the rest without a regexp, which would backtrack on overlaps. */
function splitVersionPart(part) {
  const { length } = part;
  let i = 0;
  const readNumber = () => {
    const start = i;
    if (part[i] === '-') i += 1;
    while (i < length && isDigit(part[i])) i += 1;
    return parseInt(part.slice(start, i), 10) || 0;
  };
  const a = readNumber();
  const textStart = i;
  while (i < length && part[i] !== '-' && !isDigit(part[i])) i += 1;
  const b = part.slice(textStart, i);
  const c = readNumber();
  return [a, b, c, part.slice(i)];
}

export function compareVersions(a, b) {
  const x = splitVersion(a);
  const y = splitVersion(b);
  for (let i = 0; i < x.length; i += 1) {
    if (i % 2) {
      if (!x[i] && y[i]) return 1;
      if (x[i] && !y[i]) return -1;
    }
    if (x[i] < y[i]) return -1;
    if (x[i] > y[i]) return 1;
  }
  return 0;
}

export function bumpVersion(version) {
  const str = `${version || ''}`.trim();
  if (!/\d/.test(str)) return '1.0.0';
  return str.replace(/\d+(?=\D*$)/, num => `${parseInt(num, 10) + 1}`);
}

/** The lowest version that is newer than both. */
export function nextVersion(local, remote) {
  const base = !remote || compareVersions(local || '0', remote) >= 0 ? local : remote;
  return bumpVersion(base);
}

export const normalizeName = name => `${name || ''}`.toLowerCase().trim()
  .replace(/[\s_-]*v?[\d.]+$/, '').trim();

export function gfIdFromUrl(url) {
  try {
    const { hostname, pathname } = new URL(url);
    if (hostname !== 'greasyfork.org' && !hostname.endsWith('.greasyfork.org')) return 0;
    const parts = pathname.split('/');
    return parseInt(parts[parts.indexOf('scripts') + 1], 10) || 0;
  } catch {
    return 0;
  }
}

/** Finds which of the user's Greasy Fork scripts a local script was published as. */
export function findPublished(scripts, { savedId, urls = [], name }) {
  const byId = id => id && scripts.find(s => s.id === id);
  let script = byId(+savedId);
  if (script) return { script, by: 'saved' };
  for (const url of urls) {
    script = byId(gfIdFromUrl(url));
    if (script) return { script, by: 'link' };
  }
  script = name && scripts.find(s => s.name === name);
  if (script) return { script, by: 'name' };
  const norm = normalizeName(name);
  script = norm && scripts.find(s => normalizeName(s.name) === norm);
  return script ? { script, by: 'similar' } : null;
}

/** Code as Greasy Fork would store it, for "is this already published" comparisons. */
export const normalizeCode = code => toLines(code)
  .filter(line => !/^\s*\/\/\s*@(?:downloadURL|updateURL|installURL)\s/.test(line))
  .join('\n')
  .trim();

const parseHtml = html => new DOMParser().parseFromString(html, 'text/html');

export function findUser(html) {
  const doc = parseHtml(html);
  const links = doc.querySelectorAll(
    '.user-profile-link a[href], #site-nav a[href*="/users/"], header a[href*="/users/"]');
  for (const a of links) {
    const m = /\/users\/(\d+)/.exec(a.getAttribute('href'));
    if (m) return { id: +m[1], name: a.textContent.trim() };
  }
  return null;
}

export function parseUserPage(html) {
  const doc = parseHtml(html);
  const scripts = [];
  doc.querySelectorAll('li[data-script-id]').forEach(li => {
    const { scriptId, scriptName, scriptVersion, scriptType, scriptLanguage } = li.dataset;
    if (li.closest('#user-deleted-script-list') || scriptLanguage === 'css') return;
    if (!scripts.some(s => s.id === +scriptId)) {
      scripts.push({
        id: +scriptId,
        name: scriptName || '',
        version: scriptVersion || '',
        type: scriptType || '',
      });
    }
  });
  const next = doc.querySelector('a.next_page[href], a[rel="next"][href]');
  return { scripts, next: next ? next.getAttribute('href') : '' };
}
""",
    'src/background/utils/greasyfork.js': r"""import { makePause, noop } from '@/common';
import browser from '@/common/browser';
import { executeScript } from '@/common/browser-scripts-api';
import { GF_BASE, GF_ORIGIN, findUser, parseUserPage } from '@/common/greasyfork';
import { addOwnCommands } from './init';
import { getScriptById, updateScriptInfo } from './db';

const API_BASE = 'https://api.greasyfork.org/en';
const SCRIPT_PAGE_RE = /^https:\/\/greasyfork\.org\/[\w-]+\/scripts\/(\d+)(?:-[^/?#]*)?(?:[?#].*)?$/;
const FORM_PAGE_RE = /\/(?:prefill|script_versions|versions)(?:[/?#]|$)/;
const MAX_USER_PAGES = 10;

/** Asks the Greasy Fork tab where it is. Injected as text, so it is not transpiled. */
const PROBE = `({
  url: location.href,
  done: document.readyState === 'complete',
  form: !!document.querySelector('textarea[name="script_version[code]"]'),
})`;

/**
 * Greasy Fork's documented "prefill" endpoint accepts a POST of the code and shows the normal
 * post/update form with the code filled in. Sending it from a greasyfork.org page keeps the
 * request same-origin, so the user's own session cookie is used.
 */
const prefillCode = (action, code) => `((o) => {
  const f = document.createElement('form');
  f.method = 'post';
  f.enctype = 'multipart/form-data';
  f.action = o.action;
  const t = document.createElement('textarea');
  t.name = 'script_version[code]';
  t.value = o.code;
  f.append(t);
  f.hidden = true;
  document.body.append(f);
  f.submit();
  return true;
})(${JSON.stringify({ action, code })})`;

/** Returns 'sent' when the post button was clicked, 'review' when the user has to finish. */
const submitCode = opts => `((o) => {
  const area = document.querySelector('textarea[name="script_version[code]"]');
  const form = area && area.form;
  if (!form) return 'review';
  const log = form.querySelector('[name="script_version[changelog]"]');
  if (log && o.changelog) log.value = o.changelog;
  if (o.unlisted) {
    const radio = Array.from(form.querySelectorAll('input[type=radio]')).find(r => {
      const label = (r.labels && r.labels[0]) || r.closest('label');
      return /unlisted/i.test((label ? label.textContent : '') + ' ' + r.value);
    });
    if (!radio) return 'review';
    radio.checked = true;
    radio.dispatchEvent(new Event('change', { bubbles: true }));
  }
  if (!o.auto) return 'review';
  const btn = form.querySelector('[type=submit][name=commit]')
    || form.querySelector('input[type=submit], button[type=submit]');
  if (!btn) return 'review';
  btn.click();
  return 'sent';
})(${JSON.stringify(opts)})`;

async function getText(url) {
  const res = await fetch(url, { credentials: 'include' }).catch(noop);
  if (!res || !res.ok) {
    throw `Greasy Fork request failed${res ? ` (HTTP ${res.status})` : ''}`;
  }
  return res.text();
}

async function waitForPage(tabId, isReady, timeout = 60e3) {
  for (let t = 0; t < timeout; t += 500) {
    await makePause(500);
    await browser.tabs.get(tabId).catch(() => {
      throw 'The Greasy Fork tab was closed';
    });
    const page = await executeScript(tabId, PROBE, 'document_end').catch(noop);
    if (page && isReady(page)) return page;
  }
  throw 'Greasy Fork page did not load in time';
}

/** Remembers which Greasy Fork script a local script was published as, once the form succeeds. */
function trackPublish(tabId, scriptId, knownId) {
  let fromForm = false;
  const stop = () => {
    browser.tabs.onUpdated.removeListener(onUpdated);
    browser.tabs.onRemoved.removeListener(onRemoved);
  };
  function onRemoved(id) {
    if (id === tabId) stop();
  }
  function onUpdated(id, info) {
    if (id !== tabId || !info.url) return;
    const m = SCRIPT_PAGE_RE.exec(info.url);
    if (m && fromForm && (!knownId || +m[1] === knownId)) {
      stop();
      if (getScriptById(scriptId)) {
        updateScriptInfo(scriptId, { custom: { gfId: +m[1] } }).catch(noop);
      }
    }
    fromForm = FORM_PAGE_RE.test(info.url);
  }
  browser.tabs.onUpdated.addListener(onUpdated);
  browser.tabs.onRemoved.addListener(onRemoved);
}

addOwnCommands({
  /** @return {Promise<{user: ?{id: number, name: string}, scripts: Object[]}>} */
  async GfAccount() {
    const user = findUser(await getText(`${GF_BASE}/help/api`));
    if (!user) return { user: null, scripts: [] };
    const scripts = [];
    let url = `${GF_BASE}/users/${user.id}`;
    for (let i = 0; i < MAX_USER_PAGES && url; i += 1) {
      const page = parseUserPage(await getText(url));
      scripts.push(...page.scripts.filter(s => !scripts.some(old => old.id === s.id)));
      const next = page.next && new URL(page.next, GF_ORIGIN);
      url = next && next.origin === GF_ORIGIN ? next.href : '';
    }
    return { user, scripts };
  },

  /** @return {Promise<{id: number, name: string, version: string, code: string}>} */
  async GfRemote(id) {
    let info;
    try {
      info = JSON.parse(await getText(`${API_BASE}/scripts/${+id}.json`));
    } catch (err) {
      throw typeof err === 'string' ? err : 'Greasy Fork sent an unexpected reply';
    }
    const code = info.code_url ? await getText(info.code_url).catch(noop) : '';
    return { id: info.id, name: info.name, version: info.version, code: code || '' };
  },

  /**
   * @param {{ scriptId: number, code: string, gfId?: number, auto?: boolean,
   *   unlisted?: boolean, changelog?: string }} opts
   * @return {Promise<{status: 'done'|'review'|'login'|'failed', gfId?: number, url?: string}>}
   */
  async GfPublish({ scriptId, code, gfId, auto, unlisted, changelog }) {
    const action = gfId
      ? `${GF_BASE}/scripts/${+gfId}/versions/prefill`
      : `${GF_BASE}/script_versions/prefill`;
    const tab = await browser.tabs.create({ url: `${GF_BASE}/help/api`, active: true });
    await waitForPage(tab.id, p => p.done && p.url.startsWith(GF_ORIGIN));
    trackPublish(tab.id, scriptId, gfId);
    await executeScript(tab.id, prefillCode(action, code), 'document_end');
    const page = await waitForPage(tab.id, p => p.done && (
      p.form || p.url.includes('/sign_in') || p.url.includes('/prefill')
    ));
    if (!page.form) {
      return { status: page.url.includes('/sign_in') ? 'login' : 'failed' };
    }
    const sent = await executeScript(tab.id, submitCode({
      auto: !!auto,
      unlisted: !!unlisted,
      changelog: `${changelog || ''}`.trim(),
    }), 'document_end');
    if (sent !== 'sent') return { status: 'review' };
    const res = await waitForPage(tab.id, p => p.done && !p.url.includes('/prefill'), 45e3)
      .catch(noop);
    const m = res && SCRIPT_PAGE_RE.exec(res.url);
    if (!m) return { status: 'review' };
    if (getScriptById(scriptId)) await updateScriptInfo(scriptId, { custom: { gfId: +m[1] } });
    return { status: 'done', gfId: +m[1], url: res.url };
  },
});
""",
    'src/options/views/tab-installed/gf-publish.vue': r"""<template>
  <div class="modal-content gf-pub" @keydown.esc.stop="emit('close')">
    <h3 class="gf-title">Publish to Greasy Fork</h3>
    <div class="gf-sub ellipsis">
      <b v-text="localName || script.meta.name"/>
      <span v-if="localVersion" v-text="` · v${localVersion}`"/>
    </div>
    <p v-if="loading" class="gf-note" v-text="loading"/>
    <template v-else-if="!published">
      <section v-if="issues.length" class="gf-box">
        <div class="gf-label">Header check</div>
        <ul class="gf-issues">
          <li v-for="issue in issues" :key="issue.id" :class="`gf-${issue.level}`"
              v-text="issue.msg"/>
        </ul>
        <template v-if="fixKeys.length">
          <label v-for="key in fixKeys" :key="key" class="gf-field">
            <span v-text="`@${key}`"/>
            <input v-model="fix[key]" :list="key === 'license' ? 'gf-licenses' : null">
          </label>
          <datalist id="gf-licenses">
            <option v-for="lic in licenses" :key="lic" :value="lic"/>
          </datalist>
        </template>
        <button v-if="fixable" class="gf-btn gf-primary" :disabled="!!busy" @click="onFix">
          Fix header
        </button>
      </section>

      <section class="gf-box">
        <div class="gf-label">Target</div>
        <p v-if="account && !account.user" class="gf-warn">
          Not signed in to Greasy Fork (or it could not be checked).
          <a :href="signIn" target="_blank" rel="noopener noreferrer">Sign in</a>,
          then <a href="#" @click.prevent="loadAccount">retry</a>.
        </p>
        <p v-else-if="accountError" class="gf-warn" v-text="accountError"/>
        <p v-if="foreign" class="gf-warn">
          This script came from Greasy Fork script #{{ foreign }}, which is not in your account.
          Publish only code you wrote or may redistribute.
        </p>
        <select v-model="targetId" class="gf-input" :disabled="!!busy">
          <option :value="0">Publish as a new script</option>
          <option v-for="s in targets" :key="s.id" :value="s.id">
            Update: {{ s.name }}{{ s.version ? ` (v${s.version})` : '' }}
          </option>
        </select>
        <input v-model="link" class="gf-input" placeholder="Or paste a script link / ID to update"
               :disabled="!!busy" @change="onLink">
        <p v-if="targetId && matchBy === 'saved'" class="gf-note">
          Published before from this script. Update it?
        </p>
        <p v-else-if="targetId && matchBy" class="gf-note"
           v-text="matchBy === 'similar' ? 'Found a script with a similar name. Check it is the right one.'
             : 'Found this script on your Greasy Fork account. Update it?'"/>
        <p v-if="remoteError" class="gf-warn" v-text="remoteError"/>
      </section>

      <section v-if="targetId && remote" class="gf-box">
        <div class="gf-label">Changes</div>
        <p v-if="sameCode" class="gf-note">Greasy Fork already has this exact code.</p>
        <template v-if="nameMismatch">
          <p class="gf-warn">
            Name mismatch. Greasy Fork: “{{ remote.name }}”. Local: “{{ localName }}”.
          </p>
          <label class="gf-radio">
            <input v-model="nameChoice" type="radio" value="local">
            Rename it to “{{ localName }}”
          </label>
          <label class="gf-radio">
            <input v-model="nameChoice" type="radio" value="remote">
            Keep “{{ remote.name }}”
          </label>
        </template>
        <template v-if="needBump">
          <p class="gf-warn">
            Version mismatch. Greasy Fork has v{{ remote.version }}, local is v{{ localVersion }}.
            Greasy Fork needs a higher version.
          </p>
          <label class="gf-radio">
            <input v-model="bump" type="checkbox">
            Use version
            <input v-model="newVersion" class="gf-ver" :disabled="!bump">
          </label>
          <p v-if="bumpInvalid" class="gf-error">Must be higher than v{{ remote.version }}.</p>
        </template>
        <p v-else-if="remote.version" class="gf-note">
          v{{ remote.version }} on Greasy Fork → v{{ localVersion }}
        </p>
        <textarea v-model="changelog" class="gf-input" rows="2" placeholder="Changelog (optional)"
                  :disabled="!!busy"/>
      </section>
      <section v-else-if="!targetId" class="gf-box">
        <label class="gf-radio">
          <input v-model="unlisted" type="checkbox"> Unlisted (only people with the link)
        </label>
      </section>
    </template>
    <p v-if="error" class="gf-error" v-text="error"/>
    <p v-if="result" :class="result.ok ? 'gf-ok' : 'gf-warn'">
      <span v-text="result.text"/>
      <a v-if="result.url" :href="result.url" target="_blank" rel="noopener noreferrer"
         v-text="' Open the script page'"/>
      <a v-if="result.login" :href="signIn" target="_blank" rel="noopener noreferrer"
         v-text="' Sign in'"/>
    </p>

    <p v-if="busy" class="gf-note" v-text="busy"/>
    <div class="gf-actions">
      <button class="gf-btn gf-primary" :disabled="!canPublish" @click="publish(true)"
              v-text="targetId ? 'Update now' : 'Publish now'"/>
      <button class="gf-btn" :disabled="!canPublish" @click="publish(false)">
        Review on Greasy Fork
      </button>
      <button class="gf-btn" @click="emit('close')">Close</button>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue';
import { sendCmdDirectly } from '@/common/messaging';
import {
  GF_BASE, GF_LICENSES, checkHeader, compareVersions, findPublished, fixHeader,
  getMeta, gfIdFromUrl, nextVersion, normalizeCode, setMeta,
} from '@/common/greasyfork';

const props = defineProps({
  script: { type: Object, required: true },
});
const emit = defineEmits(['close']);

const id = props.script.props.id;
const signIn = `${GF_BASE}/users/sign_in`;
const licenses = GF_LICENSES;
const code = ref('');
const loading = ref('Loading…');
const busy = ref('');
const error = ref('');
const result = ref(null);
const account = ref(null);
const accountError = ref('');
const targetId = ref(0);
const matchBy = ref('');
const remote = ref(null);
const remoteError = ref('');
const link = ref('');
const nameChoice = ref('local');
const bump = ref(true);
const newVersion = ref('');
const changelog = ref('');
const unlisted = ref(false);
const foreign = ref(0);
const published = ref(false);
const fix = reactive({
  name: '', namespace: '', version: '1.0.0', description: '', license: 'MIT',
});

const errText = err => err?.message || `${err}`;
const scripts = computed(() => account.value?.scripts || []);
const targets = computed(() => {
  const list = [...scripts.value];
  const gfId = targetId.value;
  if (gfId && !list.some(s => s.id === gfId)) {
    list.push({ id: gfId, name: remote.value?.name || `#${gfId}`, version: remote.value?.version });
  }
  return list;
});
const issues = computed(() => (code.value ? checkHeader(code.value) : []));
const fixable = computed(() => issues.value.some(i => i.fixable));
const fixKeys = computed(() => ['name', 'description', 'version', 'namespace', 'license']
  .filter(key => issues.value.some(i => i.id === key)));
const blocked = computed(() => issues.value.some(i => i.level === 'error'));
const localName = computed(() => getMeta(code.value, 'name'));
const localVersion = computed(() => getMeta(code.value, 'version'));
const nameMismatch = computed(() => !!remote.value?.name && remote.value.name !== localName.value);
const sameCode = computed(() => !!remote.value?.code
  && normalizeCode(code.value) === normalizeCode(remote.value.code));
const needBump = computed(() => !!remote.value?.version && !sameCode.value
  && !!localVersion.value && compareVersions(localVersion.value, remote.value.version) <= 0);
const bumpInvalid = computed(() => needBump.value && bump.value
  && (!newVersion.value || compareVersions(newVersion.value, remote.value.version) <= 0));
const canPublish = computed(() => !loading.value && !busy.value && !published.value
  && !blocked.value && !bumpInvalid.value);

watch(() => nextVersion(localVersion.value, remote.value?.version), val => {
  newVersion.value = val;
}, { immediate: true });
watch(targetId, loadRemote);

function onLink() {
  const text = link.value.trim();
  const gfId = /^\d+$/.test(text) ? +text : gfIdFromUrl(text);
  if (!gfId) {
    error.value = text ? 'Could not find a script ID in that link.' : '';
    return;
  }
  error.value = '';
  matchBy.value = '';
  targetId.value = gfId;
}

async function save(text) {
  const res = await sendCmdDirectly('ParseScript', {
    id,
    code: text,
    message: '',
    bumpDate: true,
  });
  return res?.code || text;
}

async function onFix() {
  busy.value = 'Saving header…';
  error.value = '';
  try {
    code.value = await save(fixHeader(code.value, fix));
  } catch (err) {
    error.value = errText(err);
  }
  busy.value = '';
}

async function loadRemote(gfId) {
  remote.value = null;
  remoteError.value = '';
  if (!gfId) return;
  busy.value = 'Checking Greasy Fork…';
  try {
    const info = await sendCmdDirectly('GfRemote', gfId);
    if (targetId.value === gfId) remote.value = info;
  } catch (err) {
    if (targetId.value === gfId) {
      remoteError.value = `Could not read the published script (${errText(err)}).`;
      const own = scripts.value.find(s => s.id === gfId);
      if (own) remote.value = { id: gfId, name: own.name, version: own.version, code: '' };
    }
  }
  busy.value = '';
}

async function loadAccount() {
  accountError.value = '';
  loading.value = 'Checking Greasy Fork…';
  const { custom, meta } = props.script;
  const urls = [
    custom.lastInstallURL, custom.downloadURL, custom.updateURL, custom.homepageURL,
    meta.downloadURL, meta.updateURL, meta.homepageURL, meta.supportURL,
  ];
  const savedId = +custom.gfId || 0;
  try {
    account.value = await sendCmdDirectly('GfAccount');
  } catch (err) {
    account.value = null;
    accountError.value = `Could not check your Greasy Fork account (${errText(err)}). `
      + 'You can still paste a script link to update, or publish a new one.';
  }
  const user = account.value?.user;
  if (user) fix.namespace = `https://greasyfork.org/users/${user.id}`;
  const found = findPublished(scripts.value, { savedId, urls, name: localName.value });
  if (found) {
    matchBy.value = found.by;
    targetId.value = found.script.id;
  } else if (savedId) {
    matchBy.value = 'saved';
    targetId.value = savedId;
  }
  const fromUrl = urls.map(gfIdFromUrl).find(Boolean) || 0;
  foreign.value = user && fromUrl && !savedId && !scripts.value.some(s => s.id === fromUrl)
    ? fromUrl : 0;
  loading.value = '';
}

async function publish(auto) {
  busy.value = 'Preparing…';
  error.value = '';
  result.value = null;
  try {
    let next = code.value;
    if (needBump.value && bump.value) next = setMeta(next, 'version', newVersion.value);
    if (next !== code.value) code.value = await save(next);
    const upload = targetId.value && nameMismatch.value && nameChoice.value === 'remote'
      ? setMeta(code.value, 'name', remote.value.name)
      : code.value;
    busy.value = 'Greasy Fork is open in a new tab…';
    const res = await sendCmdDirectly('GfPublish', {
      scriptId: id,
      code: upload,
      gfId: targetId.value,
      auto,
      unlisted: !targetId.value && unlisted.value,
      changelog: changelog.value,
    });
    if (res.status === 'done') {
      result.value = { ok: true, text: 'Published on Greasy Fork.', url: res.url };
      published.value = true;
    } else if (res.status === 'review') {
      result.value = {
        ok: true,
        text: 'Greasy Fork has your code filled in. Check it there and press the post button. '
          + 'If it shows a warning, tick it and post again.',
      };
    } else if (res.status === 'login') {
      result.value = { ok: false, login: true, text: 'Sign in to Greasy Fork, then try again.' };
    } else {
      error.value = 'Greasy Fork did not accept the request. Check the open tab for details.';
    }
  } catch (err) {
    error.value = errText(err);
  }
  busy.value = '';
}

async function init() {
  try {
    code.value = await sendCmdDirectly('GetScriptCode', id);
    fix.name = getMeta(code.value, 'name') || props.script.meta.name || '';
    fix.description = getMeta(code.value, 'description') || fix.name;
    fix.version = getMeta(code.value, 'version') || '1.0.0';
    fix.namespace = getMeta(code.value, 'namespace') || 'Violentmonkey Scripts';
    fix.license = getMeta(code.value, 'license') || 'MIT';
    await loadAccount();
  } catch (err) {
    error.value = errText(err);
    loading.value = '';
  }
}

init();
</script>

<style>
.gf-pub {
  box-sizing: border-box;
  width: 94vw;
  max-width: 30rem;
  max-height: 92vh;
  overflow-y: auto;
  margin: 4vh auto;
  text-align: left;
  border-radius: 14px;
  font-size: 14px;
}
.gf-pub .gf-title {
  margin: 0 0 2px;
  font-size: 18px;
}
.gf-pub .gf-sub {
  margin-bottom: 10px;
  color: var(--fill-9);
}
.gf-pub .gf-box {
  margin: 0 0 10px;
  padding: 10px;
  border: 1px solid var(--fill-2);
  border-radius: 10px;
}
.gf-pub .gf-label {
  margin-bottom: 4px;
  font-size: 12px;
  font-weight: bold;
  text-transform: uppercase;
  color: var(--fill-8);
}
.gf-pub .gf-issues {
  margin: 0 0 6px;
  padding-left: 18px;
}
.gf-pub p {
  margin: 4px 0;
}
.gf-pub .gf-error { color: #c62828; }
.gf-pub .gf-warn { color: #b26a00; }
.gf-pub .gf-ok { color: #2e7d32; }
.gf-pub .gf-note { color: var(--fill-9); }
.gf-pub .gf-field {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 4px 0;
}
.gf-pub .gf-field > span {
  flex: 0 0 6.5em;
  font-family: monospace;
}
.gf-pub .gf-field > input,
.gf-pub .gf-input {
  box-sizing: border-box;
  flex: 1;
  width: 100%;
  min-width: 0;
  margin: 4px 0;
  padding: 6px 8px;
  font: inherit;
}
.gf-pub .gf-ver {
  width: 8em;
  padding: 2px 6px;
}
.gf-pub .gf-radio {
  display: block;
  margin: 4px 0;
}
.gf-pub .gf-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}
.gf-pub .gf-btn {
  padding: 8px 14px;
  border: 1px solid var(--fill-3);
  border-radius: 8px;
  background: var(--fill-0-5);
  color: var(--fg);
  font: inherit;
  cursor: pointer;
}
.gf-pub .gf-btn.gf-primary {
  border-color: transparent;
  background: var(--md-primary, #6366f1);
  color: #fff;
}
.gf-pub .gf-btn:disabled {
  opacity: .5;
  cursor: default;
}
</style>
""",
    'src/options/views/tab-installed/gf-publish-open.js': r"""import { h } from 'vue';
import { showModal } from '@/common/ui';
import GfPublish from './gf-publish';

export default function openGfPublish(script) {
  const modal = showModal(() => h(GfPublish, {
    script,
    onClose: () => modal.close(),
  }), {
    backdrop: { close: false },
    transition: 'in-out',
  });
}
""",
    'test/common/greasyfork.test.js': r"""import {
  bumpVersion, checkHeader, compareVersions, findPublished, findUser, fixHeader, getMeta,
  gfIdFromUrl, nextVersion, normalizeCode, normalizeName, parseUserPage, setMeta,
} from '@/common/greasyfork';

const GOOD = `\
// ==UserScript==
// @name        A
// @namespace   ns
// @version     1.0
// @description d
// @license     MIT
// @match       *://x.com/*
// ==/UserScript==
console.log(1);
`;
const BAD = `


// ==UserScript==
//@name        A
// @match       *://x.com/*
// ==/UserScript==
console.log(1);
`;
const ids = code => checkHeader(code).map(i => i.id);

test('compareVersions follows Greasy Fork rules', () => {
  expect(compareVersions('1.0.1', '1.0.0')).toBe(1);
  expect(compareVersions('1.0', '1.0.0')).toBe(0);
  expect(compareVersions('1.10', '1.9')).toBe(1);
  expect(compareVersions('1.0.0-beta', '1.0.0')).toBe(-1);
  expect(compareVersions('0.9', '1.0')).toBe(-1);
  expect(compareVersions('2.1.1', '2.1.1')).toBe(0);
});

test('bumpVersion / nextVersion', () => {
  expect(bumpVersion('2.1.1')).toBe('2.1.2');
  expect(bumpVersion('3.0')).toBe('3.1');
  expect(bumpVersion('1.9')).toBe('1.10');
  expect(bumpVersion('')).toBe('1.0.0');
  expect(nextVersion('2.0.0', '2.1.0')).toBe('2.1.1');
  expect(nextVersion('2.2.0', '2.1.0')).toBe('2.2.1');
  expect(compareVersions(nextVersion('1.0', '1.0'), '1.0')).toBe(1);
});

test('normalizeName ignores trailing numbers', () => {
  expect(normalizeName('Instagram Performance Booster 2')).toBe('instagram performance booster');
  expect(normalizeName('Foo v1.2.3')).toBe('foo');
  expect(normalizeName('Foo')).toBe('foo');
});

test('gfIdFromUrl', () => {
  expect(gfIdFromUrl('https://update.greasyfork.org/scripts/12345/Name.user.js')).toBe(12345);
  expect(gfIdFromUrl('https://greasyfork.org/en/scripts/9-name')).toBe(9);
  expect(gfIdFromUrl('https://greasyfork.org/en/scripts/by-site/x.com')).toBe(0);
  expect(gfIdFromUrl('https://evil.com/scripts/5')).toBe(0);
  expect(gfIdFromUrl('nope')).toBe(0);
});

test('checkHeader', () => {
  expect(checkHeader(GOOD)).toEqual([]);
  expect(ids(BAD)).toEqual(['top', 'spacing', 'description', 'version', 'namespace', 'license']);
  expect(ids('// ==UserScript==\n// @name A\n// @namespace n\n// @version 1\n'
    + '// @description d\n// ==/UserScript==\nx')).toEqual(['match', 'license']);
  expect(ids('console.log(1)')).toEqual(['block']);
  expect(ids(`\uFEFF${GOOD}`)).toEqual(['top']);
  expect(ids(GOOD.replace(/\n/g, '\r\n'))).toEqual([]);
  expect(ids(`${GOOD}function${'a'.repeat(5001)}`)).toContain('minified');
});

test('fixHeader adds what is missing and never overwrites', () => {
  const fixed = fixHeader(BAD, {
    name: 'N',
    namespace: 'https://greasyfork.org/users/1',
    version: '1.0.0',
    description: 'Desc\nmore',
    license: 'MIT',
  });
  expect(fixed.startsWith('// ==UserScript==\n')).toBe(true);
  expect(ids(fixed)).toEqual([]);
  expect(getMeta(fixed, 'name')).toBe('A');
  expect(getMeta(fixed, 'description')).toBe('Desc more');
  expect(fixed.endsWith('console.log(1);\n')).toBe(true);
  expect(fixed.split('// ==UserScript==')).toHaveLength(2);
  expect(fixHeader(GOOD, { license: 'GPL' })).toBe(GOOD);
});

test('fixHeader creates a header when there is none', () => {
  const out = fixHeader('alert(1)\n', {
    name: 'N', namespace: 'n', version: '1', description: 'd', license: 'MIT',
  });
  expect(out.startsWith('// ==UserScript==\n// @name')).toBe(true);
  expect(out.endsWith('alert(1)\n')).toBe(true);
});

test('fixHeader fills an empty key', () => {
  const out = fixHeader('// ==UserScript==\n// @name A\n// @description\n// ==/UserScript==\nx',
    { description: 'D' });
  expect(getMeta(out, 'description')).toBe('D');
});

test('setMeta', () => {
  expect(getMeta(setMeta(GOOD, 'version', '1.1'), 'version')).toBe('1.1');
  expect(getMeta(setMeta(GOOD, 'name', 'Z'), 'name')).toBe('Z');
  expect(getMeta(setMeta(GOOD.replace('// @license     MIT\n', ''), 'license', 'ISC'), 'license'))
    .toBe('ISC');
  expect(setMeta('x', 'a', 'b')).toBe('x');
  expect(setMeta(GOOD, 'name', 'Z\n// @evil 1')).not.toContain('\n// @evil');
});

test('normalizeCode ignores update URLs and line endings', () => {
  expect(normalizeCode('// ==UserScript==\n// @name A\n// @downloadURL https://x\n'
    + '// ==/UserScript==\nx\n')).toBe(normalizeCode('// ==UserScript==\r\n// @name A\r\n'
    + '// ==/UserScript==\r\nx'));
});

test('findPublished', () => {
  const scripts = [{ id: 1, name: 'Foo Bar' }, { id: 2, name: 'Other 3' }, { id: 3, name: 'Another' }];
  expect(findPublished(scripts, { savedId: 3, name: 'zzz' }).by).toBe('saved');
  expect(findPublished(scripts, {
    urls: ['https://update.greasyfork.org/scripts/2/x.user.js'],
    name: 'zzz',
  }).script.id).toBe(2);
  expect(findPublished(scripts, { name: 'Foo Bar' }).by).toBe('name');
  expect(findPublished(scripts, { name: 'Other 4' })).toMatchObject({ by: 'similar', script: { id: 2 } });
  expect(findPublished(scripts, { name: 'Nothing' })).toBeNull();
  expect(findPublished(scripts, { savedId: 99, name: 'Foo Bar' }).script.id).toBe(1);
});

test('findUser / parseUserPage', () => {
  expect(findUser('<header><nav id="site-nav"><span class="user-profile-link">'
    + '<a href="/en/users/1234-bob">Bob</a></span></nav></header>')).toEqual({ id: 1234, name: 'Bob' });
  expect(findUser('<header><nav id="site-nav"><a href="/en/users/sign_in">Sign in</a>'
    + '<a href="/en/users">Users</a></nav></header>')).toBeNull();
  const page = parseUserPage(`
    <ol>
      <li data-script-id="10" data-script-name="One" data-script-version="1.2"
          data-script-type="public" data-script-language="js"></li>
      <li data-script-id="11" data-script-name="Style" data-script-language="css"></li>
      <li data-script-id="12" data-script-name="Unl" data-script-version="3"
          data-script-type="unlisted"></li>
    </ol>
    <ul id="user-deleted-script-list"><li data-script-id="13" data-script-name="Del"></li></ul>
    <a rel="next" href="/en/users/1234-bob?page=2">Next</a>`);
  expect(page.scripts.map(s => s.id)).toEqual([10, 12]);
  expect(page.scripts[0]).toEqual({ id: 10, name: 'One', version: '1.2', type: 'public' });
  expect(page.next).toBe('/en/users/1234-bob?page=2');
});
""",
}


def apply_patches(root: Path):
    for i, (rel, old, new) in enumerate(PATCHES, 1):
        path = root / rel
        text = path.read_text(encoding='utf-8')
        count = text.count(old)
        if count != 1:
            sys.exit(f'[patch {i}] FAILED: anchor found {count}x (expected 1) in {rel}\n--- anchor ---\n{old}')
        path.write_text(text.replace(old, new), encoding='utf-8')
        print(f'[patch {i}] OK: {rel}')
    for rel, content in NEW_FILES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        print(f'[new file] OK: {rel}')


if __name__ == '__main__':
    apply_patches(Path(sys.argv[1] if len(sys.argv) > 1 else '.'))
