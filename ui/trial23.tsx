import React from 'react'
import {createRoot} from 'react-dom/client'
import {Runway23,scenario} from './Runway23'
const el=document.getElementById('sim23')!
createRoot(el).render(<Runway23 trial t={v=>v} read={async()=>scenario()} buy={()=>document.getElementById('purchase23')?.click()}/>)
