// Parse every module in world/src and report syntax errors with file and line. Run by shot.sh before each render.
import { readdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import vm from 'node:vm';
import { spawnSync } from 'node:child_process';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'world', 'src');
for (const rel of readdirSync(root, { recursive: true })) {
  if (!rel.endsWith('.js')) continue;
  const file = path.join(root, rel);
  const code = readFileSync(file, 'utf8');
  try {
    new vm.SourceTextModule(code);
  } catch (e) {
    // only the command-line check prints the offending line
    const out = spawnSync(process.execPath, ['--input-type=module', '--check'], { input: code }).stderr.toString();
    console.error(`SYNTAX ERROR in world/src/${rel.replaceAll('\\', '/')}: ${e.message}\n${out.split('\n').slice(0, 3).join('\n').replace('[stdin]', 'line')}`);
  }
}
