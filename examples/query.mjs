import {load,search} from "./reader.mjs";
import {readFile} from "node:fs/promises";
import path from "node:path";
const [base,query]=process.argv.slice(2);
const book=await load(base,null,/^https?:/.test(base)?undefined:file=>readFile(path.join(base,file)));
const result=search(book,query);
console.log(JSON.stringify({...result,version:book.manifest.version,results:result.ids.map(id=>book.entries[id])},null,2));
