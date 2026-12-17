"""Build the two Breeze CPU graphs from the pinned full precision files."""
import hashlib
from pathlib import Path
import sys
from collections import Counter
import numpy as np
import onnx
from onnx import helper, numpy_helper as nh


HASHES = {'bert':'3ff4915c23214f70a25fdf16f0f14ea0c0f2049510ea9cda80788dcf68f4d009',
          'synth':'b9b8b42574ba4bc830489bc1227182af06f479f61b064001b91c8053cc75b81e'}

def pack_weights(model):
    graph = model.graph
    axes = {}
    for n in graph.node:
        # Only quantize learned weights. Keep activations, recurrent states and
        # accumulators in FP32 to avoid U8S8 saturation on older x86 processors.
        if n.op_type == 'LSTM':
            for key in n.input[1:3]:
                axes[key] = 1
        elif n.op_type == 'MatMul':
            axes[n.input[1]] = 1
        elif n.op_type in ('Conv','ConvTranspose','Gemm'):
            axis = int(n.op_type == 'ConvTranspose')
            if n.op_type=='Gemm':
                axis = 1 - next((a.i for a in n.attribute if a.name=='transB'), 0)
            axes[n.input[1]] = axis
    for w in list(graph.initializer):
        if w.name not in axes or w.data_type!=onnx.TensorProto.FLOAT:
            continue
        a = nh.to_array(w)
        if a.ndim < 2: continue
        axis = axes[w.name]
        reduce_dims = tuple(i for i in range(a.ndim) if i!=axis)
        scale = np.maximum(np.max(np.abs(a),axis=reduce_dims,keepdims=True)/127,1e-12)
        q = np.rint(a/scale).clip(-127,127).astype(np.int8)
        vals = [q, scale.flatten(), np.zeros(scale.size, np.int8)]
        names = [w.name+s for s in ('_i8','_scale','_zero')]
        graph.initializer.extend(nh.from_array(x,n) for x,n in zip(vals,names))
        graph.node.insert(0,helper.make_node('DequantizeLinear',names,[w.name],axis=axis,name=w.name+'_decode'))
        graph.initializer.remove(w)

def build(src, dst):
    dst.mkdir(exist_ok=True,parents=True)
    for key,digest in HASHES.items():
        file = 'bambu_'+key+'.onnx'
        if hashlib.sha256((src/file).read_bytes()).hexdigest()!=digest:
            raise ValueError('Unexpected source hash: '+file)
        temp = dst/(file+'.tmp.onnx')
        model = onnx.load(src/file)
        for output in model.graph.output:
            if output.name == "frames" and not output.type.tensor_type.HasField("shape"):
                output.type.tensor_type.shape.dim.add(dim_param="batch")
                output.type.tensor_type.shape.dim.add(dim_param="tokens")
        pack_weights(model)
        print(file,Counter(n.op_type for n in model.graph.node).most_common(40))
        onnx.checker.check_model(model)
        onnx.save(model, temp)
        temp.replace(dst/file)

if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]))
