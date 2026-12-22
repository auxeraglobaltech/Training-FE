// RX decision explorer logic. Mirrors macsec_rx_model::check() in macsec_pkg.sv.
// Inlined into macsec-7-day-training.html and checked against the SV model by
// tools/check_rx_explorer.js (every combination).
// o = {vf:'disabled'|'check'|'strict', tagged:bool, broken:bool, ec:'11'|'00'|'10',
//      sa:bool, pn:'new'|'window'|'old', rp:bool, icv:'good'|'bad'}
var RX_COUNTER = {
  R_UNTAGGED: 'InPktsUntagged', R_NOTAG: 'InPktsNoTag', R_BADTAG: 'InPktsBadTag',
  R_KAY: 'none (KaY frame, not for the Controlled Port)', R_NOSA: 'InPktsNoSA',
  R_NOSAERR: 'InPktsNoSAError', R_LATE: 'InPktsLate', R_NOTVALID: 'InPktsNotValid',
  R_INVALID: 'InPktsInvalid', R_UNCHECKED: 'InPktsUnchecked', R_DELAYED: 'InPktsDelayed',
  R_OK: 'InPktsOK'
};
function rxDecide(o) {
  var path = [], strict = (o.vf === 'strict');
  function done(code, dlv) { return { path: path, code: code, counter: RX_COUNTER[code], deliver: dlv }; }
  if (!o.tagged) {
    path.push('EtherType is not 88E5');
    if (strict) { path.push('strict mode: untagged frames are dropped'); return done('R_NOTAG', false); }
    path.push('check/disabled mode: deliver as is'); return done('R_UNTAGGED', true);
  }
  path.push('EtherType 88E5: a MACsec frame');
  var E = o.ec.charAt(0) === '1', C = o.ec.charAt(1) === '1';
  if (E && !C) { path.push('E=1, C=0: reserved for the KaY, not delivered'); return done('R_KAY', false); }
  if (o.broken) { path.push('SecTAG breaks a rule (V, ES/SCB with SC, SL, PN=0 or length)'); return done('R_BADTAG', false); }
  path.push('SecTAG is well formed');
  if (!o.sa) {
    path.push('no matching SC or no SA in use for this AN');
    if (strict || C) { path.push(strict ? 'strict mode: drop' : 'C=1: the data is unreadable, drop'); return done('R_NOSAERR', false); }
    path.push('not strict and C=0: deliver without checking'); return done('R_NOSA', true);
  }
  path.push('SA found');
  var late = (o.pn === 'old');
  if (late && o.rp) { path.push('PN below the lowest acceptable PN, replay protect on: drop'); return done('R_LATE', false); }
  path.push(late ? 'PN is late, but replay protect is off: continue' : 'PN passes the replay pre-check');
  if (o.vf === 'disabled' && !C) {
    path.push('validation disabled and C=0: no ICV check');
    return done(late ? 'R_DELAYED' : 'R_UNCHECKED', true);
  }
  if (o.icv === 'bad') {
    path.push('ICV check fails; PN state does not move');
    if (strict || C) { path.push(strict ? 'strict mode: drop' : 'C=1: drop'); return done('R_NOTVALID', false); }
    path.push('check mode and C=0: deliver, count as invalid'); return done('R_INVALID', true);
  }
  path.push('ICV check passes; next PN and lowest PN may move now');
  return done(late ? 'R_DELAYED' : 'R_OK', true);
}
if (typeof module !== 'undefined') module.exports = { rxDecide: rxDecide, RX_COUNTER: RX_COUNTER };
