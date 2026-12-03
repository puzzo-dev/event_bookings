function t(){return window.desk_base||window.boot?.desk_base||(String(window.frappe_version||window.boot?.frappe_version||"").startsWith("15.")?"/app":"/desk")}function r(e,n){const o=t().replace(/\/$/,""),s=`${e}/${encodeURIComponent(n)}`.replace(/^\//,"");return`${o}/${s}`}export{r as d};
//# sourceMappingURL=desk-CgMjEu-U.js.map
