// Uses TypeScript only as a JSX transpiler; no bundler or network required for generated demo.
const fs=require('fs'),path=require('path'),ts=require('typescript');
const root=__dirname;const jsx=fs.readFileSync(path.join(root,'src/App.jsx'),'utf8').replace("import React from 'react';",'').replace('export default class App','class App');
const js=ts.transpileModule(jsx,{compilerOptions:{jsx:ts.JsxEmit.React,target:ts.ScriptTarget.ES2020,module:ts.ModuleKind.None}}).outputText;
fs.writeFileSync(path.join(root,'offline/app.js'),js+'\nReactDOM.render(React.createElement(App),document.getElementById("root"));\n');
fs.copyFileSync(path.join(root,'src/style.css'),path.join(root,'offline/style.css'));
