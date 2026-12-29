const esbuild=require('esbuild')
esbuild.buildSync({entryPoints:['trial23.tsx'],bundle:true,format:'iife',outfile:'../cloud/trial23.js',minify:true,legalComments:'inline',target:'es2020',define:{'process.env.NODE_ENV':'"production"'}})
