import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, realpathSync } from 'node:fs';
import { readFile, readdir } from 'node:fs/promises';
import { dirname, relative, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import ts from 'typescript';
import { filesBelow } from './validate-layout.mjs';

const root = process.cwd();
const config = ts.readConfigFile('tsconfig.json', ts.sys.readFile);
assert(!config.error, 'Cannot read TypeScript configuration.');
const options = ts.parseJsonConfigFileContent(config.config, ts.sys, root).options;

// Resolve aliases and traversal before applying the boundary, including exports,
// type imports and literal dynamic imports. Every local runtime module is checked.
export function validateRuntimeSource(file, source) {
  const document = ts.createSourceFile(file, source, ts.ScriptTarget.Latest, true);
  const local = target => {
    const path = relative(root, target).replaceAll('\\', '/');
    assert(/^(?:app|components)\//.test(path) || path === 'worker.ts'
      || /^corpus\/catalogs\/.+\.json$/.test(path) || path === 'corpus/publication/active.json',
    `${file}: forbidden runtime dependency ${path}`);
  };
  const dependency = node => {
    assert(node && ts.isStringLiteralLike(node), `${file}: runtime dependencies must use literal paths.`);
    const specifier = node.text;
    const lexical = specifier.startsWith('@/') ? resolve(root, specifier.slice(2))
      : specifier.startsWith('.') || specifier.startsWith('/') ? resolve(dirname(resolve(file)), specifier) : undefined;
    if (lexical) local(lexical);
    const resolved = ts.resolveModuleName(specifier, resolve(file), options, ts.sys).resolvedModule;
    if (resolved && !resolved.isExternalLibraryImport) local(realpathSync(resolved.resolvedFileName));
    else if (lexical) assert(existsSync(lexical), `${file}: unresolved runtime dependency ${specifier}`);
  };
  const visit = node => {
    if ((ts.isImportDeclaration(node) || ts.isExportDeclaration(node)) && node.moduleSpecifier) dependency(node.moduleSpecifier);
    if (ts.isImportTypeNode(node) && ts.isLiteralTypeNode(node.argument)) dependency(node.argument.literal);
    if (ts.isCallExpression(node) && (node.expression.kind === ts.SyntaxKind.ImportKeyword
      || ts.isIdentifier(node.expression) && node.expression.text === 'require')) dependency(node.arguments[0]);
    ts.forEachChild(node, visit);
  };
  visit(document);
  assert.doesNotMatch(source, /D1Database|env\.DB\b|drizzle/, `${file}: retired D1 runtime`);
}

export function validateCatalogue(file, document, bytes) {
  assert(bytes <= 1024 * 1024, `${file}: runtime catalogue exceeds 1 MiB; split metadata by work.`);
  const visit = (value, path = []) => {
    if (Array.isArray(value)) return value.forEach((item, index) => visit(item, [...path, index]));
    if (!value || typeof value !== 'object') return;
    for (const [key, child] of Object.entries(value)) {
      assert(!['verses', 'records', 'units', 'body', 'content', 'html', 'representations'].includes(key)
        && (key !== 'text' || path.at(-1) === 'license'), `${file}: corpus body in runtime metadata at ${[...path, key].join('/')}`);
      if (key === 'references') {
        // Two immutable API releases retain their original Gita-only inventories.
        // New works use database-backed reference systems, not bundled verse lists.
        assert(['releases/gita-bootstrap.json', 'releases/expanded-public.json'].includes(file)
          && path.length === 4 && path[0] === 'works' && path[2] === 'referenceSystems'
          && document.works[path[1]].id === 'gita' && Array.isArray(child) && child.length <= 719,
        `${file}: new per-reference inventories must stay out of runtime catalogues.`);
      }
      visit(child, [...path, key]);
    }
  };
  visit(document);
}

export async function validateDocumentation(files) {
  files ??= ['README.md', 'CONTRIBUTING.md', 'AGENTS.md', '.agents/product-marketing.md', 'corpus/README.md',
    ...await filesBelow('docs'), ...await filesBelow('scripts')]
    .filter(file => file.endsWith('.md'));
  // Local scratch evidence must not make a link pass only on one machine.
  const repositoryPaths = new Set();
  for (const file of execFileSync('git', ['ls-files', '-z'], { encoding: 'utf8' }).split('\0').filter(Boolean)) {
    for (let path = file; path !== '.'; path = dirname(path)) repositoryPaths.add(path);
  }
  for (const file of files) {
    const source = await readFile(file, 'utf8');
    for (const [, link] of source.matchAll(/\]\(([^\s)]+)/g)) {
      const target = link.split('#')[0].replace(/^<|>$/g, '');
      if (!target || /^(?:[a-z][a-z0-9+.-]*:|\/)/i.test(target)) continue;
      const resolved = resolve(dirname(file), decodeURIComponent(target));
      const path = relative(root, resolved).replaceAll('\\', '/') || '.';
      assert(path === '.' || repositoryPaths.has(path),
        `${file}: maintained link must target a tracked file or directory: ${target}; record local-only artifacts as code paths.`);
      assert(existsSync(resolved), `${file}: broken maintained link ${target}`);
    }
  }
  return files.length;
}

export async function validateRepository() {
  const runtime = [...await filesBelow('app'), ...await filesBelow('components'), 'worker.ts'].filter(file => /\.(?:ts|tsx)$/.test(file));
  for (const file of runtime) validateRuntimeSource(file, await readFile(file, 'utf8'));
  const catalogues = await filesBelow('corpus/catalogs');
  for (const file of catalogues) {
    assert(file.endsWith('.json'), `Unexpected runtime catalogue ${file}`);
    const bytes = await readFile(file);
    validateCatalogue(file.slice('corpus/catalogs/'.length), JSON.parse(bytes), bytes.length);
  }
  assert.deepEqual(await readdir('corpus/publication'), ['active.json'], 'Only publication pins belong in the runtime publication folder.');
  for (const entry of await readdir('scripts', { withFileTypes: true })) {
    assert(entry.isDirectory() || entry.name === 'README.md', `Place offline tools under a purpose directory: scripts/${entry.name}`);
  }
  for (const file of await filesBelow('scripts')) {
    assert(!file.endsWith('.lock.json'), `Source locks belong with work inputs or historical research evidence: ${file}`);
  }
  for (const file of await filesBelow('public')) {
    assert(!file.startsWith('public/data/') && !/\.(?:sql|sqlite|jsonl|csv|xml|gz|zip)$/.test(file), `Generated corpus output in public assets: ${file}`);
  }
  for (const directory of ['db', 'drizzle']) assert(!existsSync(directory), `Retired runtime directory ${directory}`);
  const pkg = JSON.parse(await readFile('package.json', 'utf8'));
  for (const name of Object.keys({ ...pkg.dependencies, ...pkg.devDependencies })) assert(!name.startsWith('drizzle'), `Retired dependency ${name}`);
  assert.doesNotMatch(await readFile('wrangler.jsonc', 'utf8'), /d1_databases|migrations_dir/);
  return { runtimeModules: runtime.length, catalogues: catalogues.length, maintainedDocuments: await validateDocumentation() };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  console.log(JSON.stringify(await validateRepository(), null, 2));
}
