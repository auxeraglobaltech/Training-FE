// Compare the page's RX explorer (rx_explorer.js) with macsec_rx_model output.
// node check_rx_explorer.js <file with COMBO lines from rx_explorer_check.sv>
var fs = require('fs');
var rxDecide = require('./rx_explorer.js').rxDecide;
var lines = fs.readFileSync(process.argv[2], 'utf8').split('\n').filter(function (l) { return l.indexOf('COMBO ') === 0; });
var bad = 0;
lines.forEach(function (l) {
  var f = l.split(/\s+/);
  var o = { vf: f[1], tagged: f[2] === '1', broken: f[3] === '1', ec: f[4], sa: f[5] === '1',
            pn: f[6], rp: f[7] === '1', icv: f[8] };
  var r = rxDecide(o);
  if (r.code !== f[9] || (r.deliver ? '1' : '0') !== f[10]) {
    bad++;
    if (bad <= 10) console.log('MISMATCH', l, '-> page says', r.code, r.deliver);
  }
});
console.log(lines.length + ' combinations compared, ' + bad + ' mismatch(es)');
process.exit(lines.length === 864 && bad === 0 ? 0 : 1);
