"use strict";
function icon112(name,size=22){
 const d={
 spark:"M12 0C14.3 8.5 15.5 9.7 24 12C15.5 14.3 14.3 15.5 12 24C9.7 15.5 8.5 14.3 0 12C8.5 9.7 9.7 8.5 12 0",
 plus:"M12 4v16M4 12h16",close:"M5 5l14 14m-14 0L19 5",minimize:"M3 12h18",maximize:"M4 4h16v16H4z",
 chat:"M4.6 16A9.8 9 0 1 1 9 20.4L2 22z",browser:"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M2 12h20M12 2c-6 5-6 15 0 20 6-5 6-15 0-20",
 planner:"M5 4H19Q22 4 22 7V19Q22 22 19 22H5Q2 22 2 19V7Q2 4 5 4ZM7 2v4m10-4v4M2 10H22",
 models:"M12 2 22 7 12 12 2 7ZM2 12l10 5 10-5M2 17l10 5 10-5",
 memory:"M5 5h14v14H5zM8 2v3m4-3v3m4-3v3M8 19v3m4-3v3m4-3v3M2 8h3m-3 4h3m-3 4h3m14-8h3m-3 4h3m-3 4h3",
 more:"M3 12h.2m8.8 0h.2m8.7 0h.2",settings:"M10 2h4l.6 2.5 2.4 1.4 2.5-.8 2 3.5-2 2v2.8l2 2-2 3.5-2.5-.8-2.4 1.4L14 22h-4l-.6-2.5L7 18.1l-2.5.8-2-3.5 2-2v-2.8l-2-2 2-3.5 2.5.8 2.4-1.4ZM16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0",
 mic:"M8 6a4 4 0 1 1 8 0v6a4 4 0 1 1-8 0ZM4 11v1a8 8 0 0 0 16 0v-1M12 20v3m-4 0h8",
 send:"M2 2 23 12 2 22 6 13 16 12 6 11Z",speaker:"M2 10v4m4-9v14m4-17v20m4-16v12m4-10v8m4-6v4",
 desk:"M5 3h14q3 0 3 3v9q0 3-3 3H5q-3 0-3-3V6q0-3 3-3ZM12 18v4m-5 0h10",
 search:"M17 10a7.5 7.5 0 1 0-15 0 7.5 7.5 0 1 0 15 0m-2 5 7 7",history:"M3 5v5h5M3 10a9 9 0 1 1 1 8M12 7v5l3 2",
 attach:"M20 11 10 21a6 6 0 0 1-8-8L13 2a4 4 0 0 1 6 6L8 19a2 2 0 0 1-3-3L15 6",
 bell:"M3 18h18q-2-2-2-6 0-8-7-8t-7 8q0 4-2 6M10 21q2 2 4 0M12 4V2",
 lock:"M4 10h16v12H4ZM7 10V7a5 5 0 0 1 10 0v3",edit:"M3 16 16 3q2-2 4 0t0 4L7 20l-5 2zM14 5l4 4",
 trash:"M3 6h18M9 6V3h6v3m-10 0 1 16h12l1-16m-9 4v8m4-8v8",
 check:"M3 12l6 6L21 5","chevron-left":"M15 4l-8 8 8 8","chevron-right":"M9 4l8 8-8 8",
 back:"M20 12H3m7-7-7 7 7 7",forward:"M4 12h17m-7-7 7 7-7 7",reload:"M21 10a9 9 0 1 0-1 7M21 4v6h-6",star:"M12 2l3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z",
 info:"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 11v6m0-10v.4",folder:"M2 5h7l3 3h10v13H2Z",
 play:"M6 3 21 12 6 21Z",pin:"M19 9a7 7 0 0 0-14 0c0 5 7 13 7 13s7-8 7-13M14 9a2 2 0 1 0-4 0 2 2 0 1 0 4 0",
 };
 const fill=["spark","send","play"].includes(name);
 return '<svg class="glyph '+name+'" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="'+(fill?"currentColor":"none")+'" stroke="currentColor" stroke-width="'+(fill?0:name==="more"?3.6:1.75)+'" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+(d[name]||d.spark)+'"/></svg>';
}
