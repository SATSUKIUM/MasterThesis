const assert = require('node:assert/strict')
const {enabled, skipped} = require('./scan')
const normal = '\\begin{writingmemo}[題]\n本文\n\\end{writingmemo}'
const star = normal.replaceAll('writingmemo', 'writingmemo*')
const skip = '\\skipnextmemo'
const main = '\\newif\\ifwritingmemos\n% \\writingmemostrue\n\\writingmemosfalse\n{\\writingmemostrue}\n'
assert.equal(enabled(main), false)
assert.equal(enabled(main + '\\writingmemostrue'), true)
function check(input, show, expected) {
  assert.deepEqual(skipped(input, show).map(r => input.slice(...r)), expected)
}
check(normal + star, false, [normal])
check(skip + star + normal, true, [star])
check(skip + normal + star, false, [normal])
check('% ' + skip + '\n' + normal, true, [])
check('\\begin{lstlisting}\n' + skip + normal + '\\end{lstlisting}' + star, false, [])
check('😀\\% ' + normal + '\\begin{writingmemo}', false, [normal])
