'''
Test Function
'''

import doctest
import pysubsea as ss

def run_doctests():
    '''
    Run doctests for the pysubsea classes
    '''
    result1 = doctest.testmod(
        ss.linepipe_tools, verbose=False,
        optionflags=doctest.NORMALIZE_WHITESPACE | doctest.ELLIPSIS
    )
    result2 = doctest.testmod(
        ss.limit_state_tools, verbose=False,
        optionflags=doctest.NORMALIZE_WHITESPACE | doctest.ELLIPSIS
    )
    result3 = doctest.testmod(
        ss.lateral_buckling_tools, verbose=False,
        optionflags=doctest.NORMALIZE_WHITESPACE | doctest.ELLIPSIS
    )
    result4 = doctest.testmod(
        ss.upheaval_buckling_tools, verbose=False,
        optionflags=doctest.NORMALIZE_WHITESPACE | doctest.ELLIPSIS
    )
    result5 = doctest.testmod(
        ss.pipe_soil_interaction_tools, verbose=False,
        optionflags=doctest.NORMALIZE_WHITESPACE | doctest.ELLIPSIS
    )
    result6 = doctest.testmod(
        ss.pipe_soil_interaction_dynamic_tools, verbose=False,
        optionflags=doctest.NORMALIZE_WHITESPACE | doctest.ELLIPSIS
    )
    result7 = doctest.testmod(
        ss.viv_cf_tools, verbose=False,
        optionflags=doctest.NORMALIZE_WHITESPACE | doctest.ELLIPSIS
    )
    total_attempted = (
        result1.attempted +
        result2.attempted +
        result3.attempted +
        result4.attempted +
        result5.attempted +
        result6.attempted +
        result7.attempted
    )
    total_failed = (
        result1.failed +
        result2.failed +
        result3.failed +
        result4.failed +
        result5.failed +
        result6.failed +
        result7.failed
    )
    total_passed = total_attempted - total_failed
    print(
        f"Doctest summary: {total_attempted} attempted,"
        f"{total_passed} passed,"
        f"{total_failed} failed."
    )


if __name__ == "__main__":
    run_doctests()
