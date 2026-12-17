(direction) => {
  // Hit-test the central area so dialogs and nested lists receive the scroll.
  const candidates = new Map();
  for (const x of [0.5, 0.35, 0.65]) {
    for (const y of [0.5, 0.35, 0.65]) {
      let node = document.elementFromPoint(innerWidth * x, innerHeight * y);
      while (node) {
        const root = node === document.scrollingElement;
        if ((root || /auto|scroll|overlay/.test(getComputedStyle(node).overflowY)) &&
            node.scrollHeight > node.clientHeight + 1) {
          candidates.set(node, (candidates.get(node) || 0) + 1);
          break;
        }
        node = node.parentElement;
      }
    }
  }
  for (const [node] of [...candidates].sort((a,b) => b[1] - a[1])) {
    const before = node.scrollTop;
    node.scrollBy({top: direction * Math.max(48, Math.min(innerHeight, node.clientHeight) * 0.8), behavior: "instant"});
    if (Math.abs(node.scrollTop - before) > 0.5) return true;
  }
  return false;
}
