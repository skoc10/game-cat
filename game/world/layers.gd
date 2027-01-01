class_name Layers
## Fizik katmanlarının bit değerleri. Adları Proje Ayarları > Layer Names bölümünde de yazılıdır.

const HOUSE := 1        ## Duvar, zemin, yerinden oynamayan mobilya
const ITEM := 2         ## Hafif eşya; kedinin yürüyüşünü durdurmaz
const CAT := 4
const GRANNY := 8
const TRIGGER := 16
const FURNITURE := 32   ## Kedinin üstüne çıkabildiği, itebildiği büyük eşya
const CAT_PUSH := 64    ## Kedinin hafif eşyayı kenara iten gövdesi ve patisi
const SHARD := 128      ## Kırık parçalar
const CLOTH := 256       ## Perde: kedi içinden geçer ama tırnaklarını geçirip tırmanır (Climb)
