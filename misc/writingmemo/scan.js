// Keep UTF-16 offsets intact for TextDocument.positionAt.
function mask(text) {
  return text.replace(/\\begin\{(lstlisting|verbatim\*?|minted|comment)\}[\s\S]*?\\end\{\1\}|\\verb\*?([^a-zA-Z\s]).*?\2|\\[\\%]|%[^\r\n]*/g,
    match => match.replace(/[^\r\n]/g, ' '))
}

function enabled(main) {
  const preamble = mask(main).split('\\begin{document}')[0]
  if (!preamble.includes('\\newif\\ifwritingmemos')) return undefined
  // Ignore local switches inside environment and macro definitions.
  let depth = 0, show = false
  for (const [token] of preamble.matchAll(/\\writingmemos(?:true|false)(?![a-zA-Z])|\\[{}]|[{}]/g)) {
    if (token === '{') depth++
    else if (token === '}') depth--
    else if (!depth && token.startsWith('\\writingmemos')) show = token.endsWith('true')
  }
  return show
}

function skipped(text, show, isMain = false) {
  const source = mask(text)
  const start = isMain ? source.indexOf('\\begin{document}') : 0
  if (start < 0 || show === undefined) return []
  const ranges = []
  let skip = false, memo
  const commands = /\\skipnextmemo(?![a-zA-Z])|\\(begin|end)\s*\{writingmemo(\*?)\}|\\end\{document\}/g
  commands.lastIndex = start
  for (const m of source.matchAll(commands)) {
    if (m[0] === '\\end{document}') break
    if (memo) {
      if (m[1] === 'end' && memo.star === m[2]) {
        if (memo.hidden) ranges.push([memo.start, m.index + m[0].length])
        memo = undefined
      }
    } else if (!m[1]) skip = true
    else if (m[1] === 'begin') {
      memo = {start: m.index, star: m[2], hidden: skip || (!show && !m[2])}
      skip = false
    }
  }
  return ranges
}

module.exports = {enabled, skipped}
