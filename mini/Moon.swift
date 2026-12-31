// SPDX-License-Identifier: GPL-3.0-or-later
import CoreGraphics
import Foundation
import ImageIO
import UniformTypeIdentifiers

let side = 1024
let space = CGColorSpace(name: CGColorSpace.sRGB)!
let context = CGContext(data:nil, width:side, height:side, bitsPerComponent:8, bytesPerRow:side*4, space:space, bitmapInfo:CGImageAlphaInfo.noneSkipLast.rawValue)!
func color(_ hex: Int, _ alpha:CGFloat = 1)->CGColor{
 let nums = [CGFloat((hex>>16)&255)/255,CGFloat((hex>>8)&255)/255,CGFloat(hex&255)/255,alpha]
 return CGColor(colorSpace:space, components:nums)!
}
func stroke(_ points:[(CGFloat,CGFloat)], width:CGFloat, ink:CGColor, close:Bool=false){
 context.beginPath()
 for (i,v) in points.enumerated(){let p=CGPoint(x:v.0,y:v.1);if i==0{context.move(to:p)}else{context.addLine(to:p)}}
 if close{context.closePath()}
 context.setStrokeColor(ink);context.setLineWidth(width);context.strokePath()
}
func fill(_ points:[(CGFloat,CGFloat)], ink:CGColor){
 context.beginPath()
 for (i,v) in points.enumerated(){let p=CGPoint(x:v.0,y:v.1);if i==0{context.move(to:p)}else{context.addLine(to:p)}}
 context.closePath();context.setFillColor(ink);context.fillPath()
}
let center = CGPoint(x:512,y:574)
func night(_ a:Int,_ b:Int){
 let g=CGGradient(colorsSpace:space,colors:[color(a),color(b)] as CFArray,locations:[0,1])!
 context.drawRadialGradient(g,startCenter:center,startRadius:8,endCenter:center,endRadius:707,options:.drawsAfterEndLocation)
}
night(0x692729,0x0d111a)
for r:CGFloat in [423,395,320]{
 context.setStrokeColor(color(0xd5ad81,r==395 ? 0.6:0.34));context.setLineWidth(r==395 ? 5:2)
 context.strokeEllipse(in:CGRect(x:512-r,y:574-r,width:r*2,height:r*2))
}
context.saveGState();context.addEllipse(in:CGRect(x:239,y:301,width:546,height:546));context.clip()
let sun=CGGradient(colorsSpace:space,colors:[color(0xffbe83),color(0xe56042),color(0x831d22)] as CFArray,locations:[0,0.48,1])!
context.drawLinearGradient(sun,start:CGPoint(x:392,y:366),end:CGPoint(x:640,y:834),options:[.drawsBeforeStartLocation,.drawsAfterEndLocation])
context.restoreGState()
let gold=color(0xf1d4a3)
for (x,h,w): (CGFloat,CGFloat,CGFloat) in [(250,375,48),(333,501,54),(425,605,32),(512,725,98),(599,605,32),(691,501,54),(774,375,48)] {
 let ink=color(0x10151c)
 let d=w*0.46
 fill([(x-w,0),(x-d,h-w*1.6),(x-w*0.6,h-w*1.35),(x-d,h-w*1.27),(x,h),(x+d,h-w*1.27),(x+w*0.6,h-w*1.35),(x+d,h-w*1.6),(x+w,0)],ink:ink)
 stroke([(x-d,h-w*1.27),(x,h),(x+d,h-w*1.27)],width:3,ink:gold)
 let t=h-w*1.90
 fill([(x-6,t-45),(x-6,t),(x,t+14),(x+6,t),(x+6,t-45)],ink:gold)
}
fill([(0,0),(0,271),(125,368),(261,236),(490,421),(666,296),(894,365),(1024,287),(1024,0)],ink:color(0x10151c))
for dx:CGFloat in [-1,1]{
 let pts:[(CGFloat,CGFloat)]=[(512,940),(512+dx*92,828),(512+dx*165,710),(512+dx*214,576),(512+dx*226,470),(512+dx*226,80)]
 stroke(pts,width:14,ink:color(0x11151c))
 stroke(pts,width:5,ink:gold)
}
stroke([(420,148),(420,278),(443,333),(512,414),(581,333),(604,278),(604,148)],width:9,ink:gold)
fill([(512,374),(528,264),(512,148),(496,264)],ink:gold)
stroke([(354,128),(670,128)],width:4,ink:gold)
let dest=CGImageDestinationCreateWithURL(URL(fileURLWithPath:"Brand.xcassets/AppIcon.appiconset/AppIcon.png") as CFURL,UTType.png.identifier as CFString,1,nil)!
CGImageDestinationAddImage(dest,context.makeImage()!,nil)
precondition(CGImageDestinationFinalize(dest))
