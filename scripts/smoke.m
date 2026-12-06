#if AUDIO_WEBRTC_STATIC
@import AudioWebRTCStatic;
#else
@import AudioWebRTCDynamic;
#endif
@import Foundation;

int main(void) {
  @autoreleasepool {
    LKRTCInitializeSSL();
    LKRTCPeerConnectionFactory *factory = [[LKRTCPeerConnectionFactory alloc] init];
    LKRTCConfiguration *configuration = [[LKRTCConfiguration alloc] init];
    configuration.sdpSemantics = LKRTCSdpSemanticsUnifiedPlan;
    LKRTCMediaConstraints *constraints =
        [[LKRTCMediaConstraints alloc] initWithMandatoryConstraints:nil optionalConstraints:nil];
    LKRTCPeerConnection *peer =
        [factory peerConnectionWithConfiguration:configuration constraints:constraints delegate:nil];
    if (!peer) {
      return 1;
    }

    LKRTCAudioSource *source = [factory audioSourceWithConstraints:constraints];
    LKRTCAudioTrack *track = [factory audioTrackWithSource:source trackId:@"audio"];
    track.isEnabled = NO;
    BOOL hasAudio = [peer addTrack:track streamIds:@[@"media"]] != nil;
    LKRTCDataChannelConfiguration *dataConfiguration = [[LKRTCDataChannelConfiguration alloc] init];
    BOOL hasDataChannel = [peer dataChannelForLabel:@"events" configuration:dataConfiguration] != nil;
    BOOL rejectsVideo = [peer addTransceiverOfType:LKRTCRtpMediaTypeVideo] == nil;
    [peer close];
    return hasAudio && hasDataChannel && rejectsVideo ? 0 : 1;
  }
}
