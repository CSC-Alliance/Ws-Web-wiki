function foundryRuleText(rule,short=false){
 const value=rule.value;
 const condition=({
  market:()=>value.toLocaleString('zh-CN')+' 现金',
  quest:()=>'《'+value+'》',
  circuit:()=>'当周可选时 · 第 '+value+' 阶',
  dojo:()=>value+(short?'':value==='Dagath 的空阁'?' · 在祭台复制':' · 研究完成后复制'),
  replacement:()=>'完成任务后 · '+value,
  mission:()=>'欧罗巴 · '+value+' · 需对应定位器',
 })[rule.kind];
 return (condition?condition():String(value))+(rule.rank?' · 集团 '+rule.rank+' 级':'');
}
