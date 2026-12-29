import json
# %%
def create_param(n_br, reactor=None):
    with open("../SIMULATOR_strain.json", encoding="utf-8") as f:
        strain = json.load(f)
    
    Params_dict = {'Parameters_shared':{}}
    if reactor is not None:
        Params_dict['Parameters_' + reactor]  = {}
    
    for i1 in range(n_br):
      Params_dict['Parameters_shared'][i1]  = strain['Parameters_shared']
      if reactor is not None:
          Params_dict['Parameters_' + reactor][i1]  = strain['Parameters_' + reactor]
    return Params_dict