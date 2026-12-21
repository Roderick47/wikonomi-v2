type Pixel = { x:number; y:number }
const separation = 28

// Use projected world pixels, independent of viewport rounding and panning.
export function mapGroups<T>(items:T[], project:(item:T)=>Pixel) {
  const groups:{center:Pixel; rows:T[]; radius:number}[]=[]
  for(const item of items){
    const point=project(item)
    const distance=(p:Pixel)=>Math.hypot(point.x-p.x,point.y-p.y)
    const group=groups.find(g=>distance(g.center)<separation)
    if(group){
      group.rows.push(item)
      group.radius=Math.max(group.radius,distance(group.center))
    } else groups.push({center:point,rows:[item],radius:0})
  }
  return groups
}

// Leaflet's Web Mercator scale doubles with every zoom level. The first
// member anchors each group, so the furthest member determines its first split.
export function nextSplit(radius:number, zoom:number, maxZoom:number) {
  for(let z=zoom+1;z<=maxZoom;z++){
    if(radius*2**(z-zoom)>=separation) return z
  }
  return null
}

// A price pin represents one report. A branch pin carries its catalogue count.
export function coverage(rows:readonly {priceCount?:number; recorded?:boolean}[]) {
  const count=rows.reduce((total,row)=>total+(row.priceCount ?? (row.recorded===false?0:1)),0)
  return {count, percent:Math.min(count,10)*10}
}
