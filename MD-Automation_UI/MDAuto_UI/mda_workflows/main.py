import business_logic_usecase01 as BusinessLogic


# ASSUMPTIONS / LIMITATIONS
# - If new fpp is in controlled state, and the fpp being replaced is not in controlled state than this new fpp needs to be manually set up and this code cannot be used.


inputs = {
    'new_fpp_gcas': '',                     # e.g. 87530404
    'new_fpp_revision':'',                  # e.g. 003
    'is_new_fpp_in_controlled_release':'',  # 'Y','N'
    'old_fpp_gcas':'',                      # e.g. 86850482
    'old_fpp_revision':'',                  # e.g. 001
    'is_old_fpp_in_controlled_release':'',  # 'Y','N'
}

# new_gcas = '20221011'
# old_gcas = '82316840'
# business_logic.wire_new_fpp(new_gcas, old_gcas)
# business_logic.create_product()
# business_logic.copy_sampling_plan(
#     'CQATEST001_Common_A410','1','CQATEST006_Common_A410'
# )
# business_logic.create_change_request()
# business_logic.create_change_log()
BusinessLogic.create_product_variant()

