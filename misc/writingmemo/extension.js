const {workspace, window, Uri, Range} = require('vscode')
const {enabled, skipped} = require('./scan')

exports.activate = context => {
  const dim = window.createTextEditorDecorationType({opacity: '0.48'})
  let timer, revision = 0
  async function refresh(id) {
    const states = new Map()
    for (const editor of window.visibleTextEditors) {
      const doc = editor.document
      const folder = workspace.getWorkspaceFolder(doc.uri)
      if (!folder || !doc.uri.path.endsWith('.tex')) continue
      const main = Uri.joinPath(folder.uri, 'src', 'main.tex')
      const isMain = doc.uri.path === main.path
      if (!isMain && !doc.uri.path.startsWith(folder.uri.path + '/src/subfiles/')) continue
      let ranges = []
      if (workspace.getConfiguration('writingmemo', doc.uri).get('dimSkipped')) {
        const key = main.toString()
        if (!states.has(key)) {
          const open = workspace.textDocuments.find(d => d.uri.toString() === key)
          try {
            states.set(key, enabled(open ? open.getText() : Buffer.from(await workspace.fs.readFile(main)).toString()))
          } catch {
            states.set(key, undefined)
          }
        }
        if (revision !== id) return
        ranges = skipped(doc.getText(), states.get(key), isMain)
          .map(([a,b]) => new Range(doc.positionAt(a), doc.positionAt(b)))
      }
      editor.setDecorations(dim, ranges)
    }
  }
  function schedule() {
    clearTimeout(timer)
    const id = ++revision
    timer = setTimeout(() => refresh(id), 100)
  }
  const watcher = workspace.createFileSystemWatcher('**/src/main.tex')
  context.subscriptions.push(dim, watcher, watcher.onDidChange(schedule),
    watcher.onDidCreate(schedule), watcher.onDidDelete(schedule),
    window.onDidChangeVisibleTextEditors(schedule),
    workspace.onDidChangeConfiguration(schedule),
    workspace.onDidChangeTextDocument(e => {
      if (e.contentChanges.length && e.document.uri.path.endsWith('.tex')) schedule()
    }),
    workspace.onDidCloseTextDocument(schedule),
    {dispose() { ++revision; clearTimeout(timer) }})
  schedule()
}
