// Self-contained MyST plugin + AnyWidget that rewrites dynamic CI, PyPI, and
// Codacy badge URLs (and their parent links) according to DOCS_TAG so every
// GitLab Pages target (/dev/, /stable/, /vX.Y.Z/) and local docs:start server
// always points at live, version-accurate endpoints without mutating README.md.

let pathMod;
let fileURLToPathFn;
if (
  typeof window === 'undefined' &&
  typeof process?.getBuiltinModule === 'function'
) {
  pathMod = process.getBuiltinModule('node:path');
  ({ fileURLToPath: fileURLToPathFn } = process.getBuiltinModule('node:url'));
}

const PLUGIN_PATH = fileURLToPathFn ? fileURLToPathFn(import.meta.url) : '';
const DOCS_TAG_RE = /^v?(\d+\.\d+\.\d+)$/;
const PYPI_VERSIONED_KINDS = new Set(['pyversions', 'v', 'l']);
const CODACY_KINDS = new Set(['Grade', 'Coverage']);
const CODACY_ID_RE = /^[A-Za-z0-9]+$/;

function parseDocsTag(rawTag) {
  const trimmed = (rawTag || '').trim();
  const match = DOCS_TAG_RE.exec(trimmed);
  if (!match) return null;
  const pypiVer = match[1];
  return { pypiVer, tagRef: `v${pypiVer}` };
}

function safeParseUrl(rawUrl) {
  if (typeof rawUrl !== 'string' || !rawUrl) return null;
  try {
    return new URL(rawUrl);
  } catch {
    return null;
  }
}

function rewritePypiParts(parts, tagInfo) {
  if (parts[0] !== 'pypi' || parts.length < 3 || parts.length > 4) return null;
  const kind = parts[1];
  const pkg = parts[2];
  if (!pkg) return null;

  if (PYPI_VERSIONED_KINDS.has(kind)) {
    if (tagInfo) {
      return {
        imageUrl: `https://img.shields.io/pypi/${kind}/${pkg}/${tagInfo.pypiVer}`,
        linkUrl: `https://pypi.org/project/${pkg}/${tagInfo.pypiVer}/`,
      };
    }
    return {
      imageUrl: `https://img.shields.io/pypi/${kind}/${pkg}`,
      linkUrl: `https://pypi.org/project/${pkg}/`,
    };
  }
  if (kind === 'dm' && parts.length === 3) {
    return {
      imageUrl: `https://img.shields.io/pypi/dm/${pkg}`,
      linkUrl: tagInfo ? null : `https://pypi.org/project/${pkg}/`,
    };
  }
  return null;
}

function rewriteCodacyParts(parts, tagInfo) {
  if (parts.length !== 4 || parts[0] !== 'project' || parts[1] !== 'badge') {
    return null;
  }
  const kind = parts[2];
  const projectId = parts[3];
  if (!CODACY_KINDS.has(kind) || !CODACY_ID_RE.test(projectId)) return null;

  const base = `https://app.codacy.com/project/badge/${kind}/${projectId}`;
  return {
    imageUrl: tagInfo ? base : `${base}?branch=develop`,
    linkUrl: null,
  };
}

function rewriteGitlabParts(parts, tagInfo) {
  const len = parts.length;
  if (len < 4 || parts[len - 1] !== 'pipeline.svg' || parts[len - 3] !== 'badges') {
    return null;
  }
  const namespace = parts.slice(0, len - 3).join('/');
  if (!namespace) return null;
  const ref = tagInfo ? tagInfo.tagRef : 'develop';
  return {
    imageUrl: `https://gitlab.com/${namespace}/badges/${ref}/pipeline.svg`,
    linkUrl: `https://gitlab.com/${namespace}/-/commits/${ref}`,
  };
}

function rewriteBadgeUrl(url, tagInfo) {
  const parsed = safeParseUrl(url);
  if (!parsed) return null;
  const parts = parsed.pathname.split('/').filter(Boolean);

  if (parsed.origin === 'https://img.shields.io') {
    return rewritePypiParts(parts, tagInfo);
  }
  if (parsed.origin === 'https://app.codacy.com') {
    return rewriteCodacyParts(parts, tagInfo);
  }
  if (parsed.origin === 'https://gitlab.com') {
    return rewriteGitlabParts(parts, tagInfo);
  }
  return null;
}

function applyBadgeRewrite(node, parent, tagInfo) {
  const source = node.urlSource || node.url;
  const rewritten = rewriteBadgeUrl(source, tagInfo);
  if (!rewritten) return false;

  node.url = rewritten.imageUrl;
  if ('urlSource' in node) {
    node.urlSource = rewritten.imageUrl;
  }
  if (rewritten.linkUrl && parent?.type === 'link') {
    parent.url = rewritten.linkUrl;
    if ('urlSource' in parent) {
      parent.urlSource = rewritten.linkUrl;
    }
  }
  return true;
}

function walkAst(node, parent, tagInfo) {
  if (!node || typeof node !== 'object') return false;
  let changed = false;
  if (node.type === 'image') {
    changed = applyBadgeRewrite(node, parent, tagInfo) || changed;
  }
  if (Array.isArray(node.children)) {
    for (const child of node.children) {
      changed = walkAst(child, node, tagInfo) || changed;
    }
  }
  return changed;
}

function syncDomBadges(root) {
  const scope = root?.querySelectorAll ? root : document;
  const imgs = scope.querySelectorAll('img[data-canonical-url]');
  for (const img of imgs) {
    const canonical = img.getAttribute('data-canonical-url') || '';
    if (rewriteBadgeUrl(canonical, null) && img.getAttribute('src') !== canonical) {
      img.setAttribute('src', canonical);
    }
  }
}

function render({ el }) {
  if (typeof document === 'undefined') return;
  const scope = el?.closest?.('article, main') || document;
  syncDomBadges(scope);
  const observer = new MutationObserver(() => {
    syncDomBadges(scope);
  });
  observer.observe(scope, { childList: true, subtree: true });
  return () => {
    observer.disconnect();
  };
}

const liveBadgesTransform = {
  name: 'myst-live-badges',
  doc: 'Rewrites dynamic CI, PyPI, and Codacy badges according to DOCS_TAG.',
  stage: 'document',
  plugin: () => (tree, file) => {
    const rawTag =
      typeof process !== 'undefined' && process.env?.DOCS_TAG
        ? process.env.DOCS_TAG
        : '';
    const tagInfo = parseDocsTag(rawTag);
    const hasBadges = walkAst(tree, null, tagInfo);
    if (!hasBadges || !pathMod || !PLUGIN_PATH || !file?.path) return;

    const relEsm = pathMod
      .relative(pathMod.dirname(file.path), PLUGIN_PATH)
      .split(pathMod.sep)
      .join('/');

    tree.children.push({
      type: 'block',
      children: [
        {
          type: 'anywidget',
          esm: relEsm,
          model: {},
          id: `myst-live-badges-${crypto.randomUUID()}`,
        },
      ],
    });
  },
};

export default {
  name: 'MyST Live Badges (Version-Aware)',
  transforms: [liveBadgesTransform],
  render,
};
