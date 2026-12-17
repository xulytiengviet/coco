"""Build the two Breeze CPU graphs from the pinned full precision files."""
import hashlib
from pathlib import Path
import sys
from collections import Counter
import numpy as np
import onnx
from onnx import helper, numpy_helper as nh
from onnxruntime.quantization import quantize_dynamic, QuantType

HASHES = {'bert':'3ff4915c23214f70a25fdf16f0f14ea0c0f2049510ea9cda80788dcf68f4d009',
          'synth':'b9b8b42574ba4bc830489bc1227182af06f479f61b064001b91c8053cc75b81e'}

def pack_weights(model):
    graph = model.graph
    axes = {}
    for n in graph.node:
        if n.op_type in ('Conv','ConvTranspose','Gemm'):
            axis = int(n.op_type == 'ConvTranspose')
            if n.op_type=='Gemm':
                axis = 1 - next((a.i for a in n.attribute if a.name=='transB'), 0)
            axes[n.input[1]] = axis
    for w in list(graph.initializer):
        if w.name not in axes or w.data_type!=onnx.TensorProto.FLOAT:
            continue
        a = nh.to_array(w)
        axis = axes[w.name]
        reduce_dims = tuple(i for i in range(a.ndim) if i!=axis)
        scale = np.maximum(np.max(np.abs(a),axis=reduce_dims,keepdims=True)/127,1e-12)
        q = np.rint(a/scale).clip(-127,127).astype(np.int8)
        vals = [q, scale.flatten(), np.zeros(scale.size, np.int8)]
        names = [w.name+s for s in ('_i8','_scale','_zero')]
        graph.initializer.extend(nh.from_array(x,n) for x,n in zip(vals,names))
        graph.node.insert(0,helper.make_node('DequantizeLinear',names,[w.name],axis=axis,name=w.name+'_decode'))
        graph.initializer.remove(w)

def sort_graph(graph):
    # ORT quantizer may place a Loop before tensors captured by its body.
    def required(node):
        result = set(node.input)
        for attr in node.attribute:
            if attr.type == onnx.AttributeProto.GRAPH:
                sub = attr.g
                local = {v.name for v in [*sub.input, *sub.initializer]}
                local.update(t for child in sub.node for t in child.output)
                for child in sub.node:
                    result |= required(child) - local
        return result
    avail = {v.name for v in [*graph.input, *graph.initializer]} | {''}
    todo = [(n,required(n)) for n in graph.node]
    done = []
    while todo:
        waiting = []
        for n,deps in todo:
            if deps <= avail:
                done.append(n)
                avail.update(n.output)
            else:
                waiting.append((n,deps))
        if len(waiting)==len(todo):
            raise RuntimeError('Unresolved dependencies')
        todo = waiting
    del graph.node[:]
    graph.node.extend(done)

def build(src, dst):
    dst.mkdir(exist_ok=True,parents=True)
    for key,digest in HASHES.items():
        file = 'bambu_'+key+'.onnx'
        if hashlib.sha256((src/file).read_bytes()).hexdigest()!=digest:
            raise ValueError('Unexpected source hash: '+file)
        temp = dst/(file+'.tmp.onnx')
        quantize_dynamic(str(src/file), str(temp), op_types_to_quantize=['MatMul','LSTM','Gemm'],
                         weight_type=QuantType.QInt8,per_channel=True,
                         extra_options={'MatMulConstBOnly':True})
        model = onnx.load(temp)
        sort_graph(model.graph)
        pack_weights(model)
        print(file,Counter(n.op_type for n in model.graph.node).most_common(40))
        onnx.checker.check_model(model)
        onnx.save(model, temp)
        temp.replace(dst/file)

if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]))
