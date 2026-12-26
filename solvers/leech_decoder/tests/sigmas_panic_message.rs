//! Integration tests for the panic message of `mc::sigmas` on an unknown coordinate-set name.

use leech_decoder::mc::sigmas;

#[test]
#[should_panic(expected = "\"odd\"")]
fn unknown_set_name_is_quoted_in_the_message() {
    let _ = sigmas(1.0, 2.0, "odd");
}

#[test]
#[should_panic(expected = "expected \"even\" or \"first\"")]
fn message_lists_the_valid_names() {
    let _ = sigmas(1.0, 2.0, "Even");
}

#[test]
fn valid_names_do_not_panic() {
    assert_eq!(sigmas(1.0, 1.0, "even"), [1.0; 24]);
    assert_eq!(sigmas(1.0, 1.0, "first"), [1.0; 24]);
}
