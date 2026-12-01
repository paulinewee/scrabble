const values = {};
for (const [pts, letters] of [[1,'EAIONRTLSU'],[2,'DG'],[3,'BCMP'],[4,'FHVWY'],[5,'K'],[8,'JX'],[10,'QZ'],[0,'?']]) {
  for (const letter of letters) values[letter] = pts;
}
const premium = new Map();
for (const [kind, pairs] of Object.entries({TW:[[0,0],[0,7]],DW:[[1,1],[2,2],[3,3],[4,4],[7,7]],TL:[[1,5],[5,5]],DL:[[0,3],[2,6],[3,7],[6,6]]})) {
  for (const [a,b] of pairs) for (const [r,c] of [[a,b],[b,a]]) {
    for (const y of [r,14-r]) for (const x of [c,14-c]) premium.set(y*15+x,kind);
  }
}
