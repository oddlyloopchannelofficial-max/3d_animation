"""Additional fitted sets, each paired to one known host. Keep the exact bone rest matrices."""
from wardrobe import *
inventory=[
 ('HUM_IND_003',[7],'Traditional Indian/CLO_007_Field_shirt'),
 ('HUM_AME_023',[7],'Professional/CLO_008_Long_field_shirt'),
 ('HUM_IND_013',[7],'Modern/CLO_019_Office_shirt'),
 ('HUM_AME_013',[1],'Modern/CLO_021_Office_trousers'),
 ('HUM_AME_008',[7,1,9,10],'Professional/CLO_024_Field_set'),
 ('HUM_IND_014',[7,1,9,10],'Professional/CLO_025_Construction'),
 ('HUM_AME_022',[1,7,9,10],'Professional/CLO_026_Factory'),
 ('HUM_IND_005',[1,7,9,10],'Professional/CLO_029_Scrubs'),
 ('HUM_IND_024',[1,7],'Modern/CLO_045_Running_set'),
 ('HUM_AME_004',[8],'Footwear/CLO_048_Work_boots'),
 ('HUM_IND_023',[9,10],'Traditional Indian/CLO_050_Straw_hat')]
if __name__=='__main__':
 for src,ids,path in inventory:garment(src,ids,path)
