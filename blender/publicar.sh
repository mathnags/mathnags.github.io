#!/usr/bin/env bash
# Converte as gravações de blender/local/saida para src/assets/quarto (WebP em 4096 e 2048 px, malha em gzip). Rodar na raiz do projeto.
set -e
S=blender/local/saida; D=src/assets/quarto; mkdir -p $D
gzip -9 -n -c $S/quarto.bin > $D/quarto.malha
node --input-type=module -e "
import sharp from 'sharp';
const S='$S',D='$D';
await Promise.all(['casca','objetos'].flatMap((a)=>['dia','noite'].flatMap((h)=>[
  sharp(S+'/'+a+'-'+h+'.png').webp({quality:93,effort:5}).toFile(D+'/'+a+'-'+h+'.webp'),
  sharp(S+'/'+a+'-'+h+'.png').resize(2048).webp({quality:90,effort:5}).toFile(D+'/'+a+'-'+h+'-leve.webp')])));
for (const h of ['dia','noite']) await sharp(S+'/cidade-'+h+'.png').resize(1024).webp({quality:82}).toFile(D+'/cidade-'+h+'.webp');
"
ls -la $D
