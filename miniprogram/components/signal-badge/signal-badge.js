const { DECISION_LABEL } = require("../../utils/api");

Component({
  properties: {
    decision: { type: String, value: "HOLD" },
    size: { type: String, value: "normal" }
  },
  data: {
    label: "持有",
    className: "hold"
  },
  observers: {
    decision(val) {
      const map = {
        BUY: { label: DECISION_LABEL.BUY, className: "buy" },
        SELL: { label: DECISION_LABEL.SELL, className: "sell" },
        HOLD: { label: DECISION_LABEL.HOLD, className: "hold" },
        WATCH: { label: DECISION_LABEL.WATCH, className: "watch" }
      };
      const item = map[val] || map.HOLD;
      this.setData(item);
    }
  }
});
