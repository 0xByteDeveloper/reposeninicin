#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V372 — GERÇEKÇİ WIN7 SP1 x86 ntdll İNŞACISI
============================================
Problem (V371 sonucu): loader son ntdll yürüyüşünde NtRaiseException'ı BULDU
(binary search indeks 34'e yakınsadı, 8 bayt isim doğruladı) ama NumberOfFunctions=102
okuyup DURDU. Gerçek Win7 ntdll: ~1729 fonksiyon / ~1343 isim. Sahte tablo anomalisi.

Çözüm: gerçek Win7 SP1 x86 ntdll taklidi:
  - Gerçek Nt* syscall isimleri (alfabetik, SSN = indeks) + Zw* aynaları
  - Gerçek Rtl*/Ldr*/Csr*/Dbg*/Etw*/Ki* isimleri (~550)
  - Nt*/Zw* stub'ları GERÇEK Win7 x86 syscall stub kodu:
      mov eax, SSN ; mov edx, 0x7FFE0300 ; call [edx] ; ret argbytes
  - KiFastSystemCall: mov edx,esp ; sysenter ; ret (gerçek baytlar — sysenter
    UC_HOOK_INSN ile yakalanır, Python tarafında dispatch edilir)
  - NumberOfFunctions=1729 (ordinal-only dolgu), OrdinalBase=1
  - KUSER_SHARED_DATA (0x7FFE0000): SystemCall işaretçisi + sürüm alanları
"""
import struct

# ---- Win7 SP1 x86 Nt* syscall listesi (alfabetik; SSN = 0x00 + indeks) ----
WIN7_X86_NT = [
 'NtAcceptConnectPort','NtAccessCheck','NtAccessCheckAndAuditAlarm','NtAccessCheckByType',
 'NtAccessCheckByTypeAndAuditAlarm','NtAccessCheckByTypeResultList',
 'NtAccessCheckByTypeResultListAndAuditAlarm','NtAccessCheckByTypeResultListAndAuditAlarmByHandle',
 'NtAddAtom','NtAddBootEntry','NtAddDriverEntry','NtAdjustGroupsToken','NtAdjustPrivilegesToken',
 'NtAlertResumeThread','NtAlertThread','NtAlertThreadByThreadId','NtAllocateLocallyUniqueId',
 'NtAllocateUserPhysicalPages','NtAllocateUuids','NtAllocateVirtualMemory','NtApphelpCacheControl',
 'NtAreMappedFilesTheSame','NtAssignProcessToJobObject','NtCallbackReturn','NtCancelIoFile',
 'NtCancelIoFileEx','NtCancelSynchronousIoFile','NtCancelTimer','NtClearEvent','NtClose',
 'NtCloseObjectAuditAlarm','NtCommitComplete','NtCommitEnlistment','NtCommitTransaction',
 'NtCompareObjects','NtCompareTokens','NtCompleteConnectPort','NtConnectPort','NtContinue',
 'NtCreateDebugObject','NtCreateDirectoryObject','NtCreateEvent','NtCreateEventPair','NtCreateFile',
 'NtCreateIoCompletion','NtCreateJobObject','NtCreateJobSet','NtCreateKey','NtCreateKeyedEvent',
 'NtCreateMailslotFile','NtCreateMutant','NtCreateNamedPipeFile','NtCreatePagingFile','NtCreatePort',
 'NtCreatePrivateNamespace','NtCreateProcess','NtCreateProcessEx','NtCreateProfile','NtCreateSection',
 'NtCreateSemaphore','NtCreateSymbolicLinkObject','NtCreateThread','NtCreateThreadEx','NtCreateTimer',
 'NtCreateToken','NtCreateTokenEx','NtCreateUserProcess','NtCreateWaitablePort','NtCreateWorkerFactory',
 'NtCurrentTeb','NtDebugActiveProcess','NtDebugContinue','NtDelayExecution','NtDeleteAtom',
 'NtDeleteBootEntry','NtDeleteDriverEntry','NtDeleteFile','NtDeleteKey','NtDeleteObjectAuditAlarm',
 'NtDeletePrivateNamespace','NtDeleteValueKey','NtDeviceIoControlFile','NtDisableLastKnownGood',
 'NtDisplayString','NtDrawText','NtDuplicateObject','NtDuplicateToken','NtEnableLastKnownGood',
 'NtEnumerateBootEntries','NtEnumerateDriverEntries','NtEnumerateKey',
 'NtEnumerateSystemEnvironmentValuesEx','NtEnumerateValueKey','NtExtendSection','NtFilterToken',
 'NtFindAtom','NtFlushBuffersFile','NtFlushInstallLicenseFile','NtFlushInstructionCache','NtFlushKey',
 'NtFlushVirtualMemory','NtFlushWriteBuffer','NtFreeUserPhysicalPages','NtFreeVirtualMemory',
 'NtFsControlFile','NtGetContextThread','NtGetCurrentProcessorNumber','NtGetDevicePowerState',
 'NtGetPlugPlayEvent','NtGetWriteWatch','NtImpersonateAnonymousToken','NtImpersonateClientOfPort',
 'NtImpersonateThread','NtInitializeRegistry','NtInitiatePowerAction','NtIsProcessInJob',
 'NtIsSystemResumeAutomatic','NtListenPort','NtLoadDriver','NtLoadKey','NtLoadKey2','NtLoadKeyEx',
 'NtLockFile','NtLockProductActivationKeys','NtLockRegistryKey','NtLockVirtualMemory',
 'NtMakePermanentObject','NtMakeTemporaryObject','NtMapCMFModule','NtMapUserPhysicalPages',
 'NtMapUserPhysicalPagesScatter','NtMapViewOfSection','NtModifyBootEntry','NtModifyDriverEntry',
 'NtNotifyChangeDirectoryFile','NtNotifyChangeKey','NtNotifyChangeMultipleKeys','NtNotifyChangeSession',
 'NtOpenChannel','NtOpenDebugObject','NtOpenDirectoryObject','NtOpenEvent','NtOpenEventPair',
 'NtOpenFile','NtOpenIoCompletion','NtOpenJobObject','NtOpenKey','NtOpenKeyedEvent',
 'NtOpenMailslotFile','NtOpenMutant','NtOpenObjectAuditAlarm','NtOpenProcess','NtOpenProcessToken',
 'NtOpenProcessTokenEx','NtOpenSection','NtOpenSemaphore','NtOpenSession','NtOpenSymbolicLinkObject',
 'NtOpenThread','NtOpenThreadToken','NtOpenThreadTokenEx','NtOpenTimer','NtPowerInformation',
 'NtPrivilegeCheck','NtPrivilegedServiceAuditAlarm','NtPrivilegeObjectAuditAlarm',
 'NtProtectVirtualMemory','NtPulseEvent','NtQueryAttributesFile','NtQueryBootEntryOrder',
 'NtQueryBootOptions','NtQueryDebugFilterState','NtQueryDefaultLocale','NtQueryDefaultUILanguage',
 'NtQueryDirectoryFile','NtQueryDirectoryObject','NtQueryEvent','NtQueryFullAttributesFile',
 'NtQueryInformationAtom','NtQueryInformationFile','NtQueryInformationJobObject',
 'NtQueryInformationPort','NtQueryInformationProcess','NtQueryInformationThread',
 'NtQueryInformationToken','NtQueryIntervalProfile','NtQueryIoCompletion','NtQueryKey',
 'NtQueryLicenseValue','NtQueryMultipleValueKey','NtQueryMutant','NtQueryObject','NtQueryOpenSubKeys',
 'NtQueryOpenSubKeysEx','NtQueryPerformanceCounter','NtQueryPortInformationProcess',
 'NtQueryQuotaInformationFile','NtQuerySection','NtQuerySecurityAttributesToken',
 'NtQuerySecurityObject','NtQuerySemaphore','NtQuerySymbolicLinkObject','NtQuerySystemEnvironmentValue',
 'NtQuerySystemEnvironmentValueEx','NtQuerySystemInformation','NtQuerySystemInformationEx',
 'NtQuerySystemTime','NtQueryTimer','NtQueryTimerResolution','NtQueryValueKey',
 'NtQueryVirtualMemory','NtQueryVolumeInformationFile','NtQueryWorkerFactory','NtQueueApcThread',
 'NtQueueApcThreadEx','NtRaiseException','NtRaiseHardError','NtReadFile','NtReadFileScatter',
 'NtReadRequestData','NtReadVirtualMemory','NtRegisterThreadTerminatePort','NtReleaseKeyedEvent',
 'NtReleaseMutant','NtReleaseSemaphore','NtReleaseWorkerFactoryWorker','NtRemoveIoCompletion',
 'NtRemoveProcessDebug','NtRenameKey','NtReplaceKey','NtReplyPort','NtReplyWaitReceivePort',
 'NtReplyWaitReceivePortEx','NtReplyWaitReplyPort','NtRequestPort','NtRequestWaitReplyPort',
 'NtResetEvent','NtResetWriteWatch','NtRestoreKey','NtResumeProcess','NtResumeThread','NtSaveKey',
 'NtSaveKeyEx','NtSaveMergedKeys','NtSecureConnectPort','NtSetBootEntryOrder','NtSetBootOptions',
 'NtSetContextThread','NtSetDebugFilterState','NtSetDefaultLocale','NtSetDefaultUILanguage',
 'NtSetEaFile','NtSetEvent','NtSetEventBoostPriority','NtSetHighEventPair',
 'NtSetHighWaitLowEventPair','NtSetInformationDebugObject','NtSetInformationFile',
 'NtSetInformationJobObject','NtSetInformationKey','NtSetInformationObject',
 'NtSetInformationProcess','NtSetInformationThread','NtSetInformationToken',
 'NtSetInformationWorkerFactory','NtSetIntervalProfile','NtSetIoCompletion','NtSetLdtEntries',
 'NtSetLowEventPair','NtSetLowWaitHighEventPair','NtSetQuotaInformationFile','NtSetSecurityObject',
 'NtSetSystemEnvironmentValue','NtSetSystemEnvironmentValueEx','NtSetSystemInformation',
 'NtSetSystemPowerState','NtSetSystemTime','NtSetThreadExecutionState','NtSetTimer','NtSetTimerEx',
 'NtSetTraceEnable','NtSetUuidSeed','NtSetValueKey','NtSetVolumeInformationFile','NtShutdownWorker',
 'NtShutdownSystem','NtSignalAndWaitForSingleObject','NtSignalAndWaitForSingleObjectEx',
 'NtStartProfile','NtStopProfile','NtSuspendProcess','NtSuspendThread','NtSystemDebugControl',
 'NtTerminateJobObject','NtTerminateProcess','NtTerminateThread','NtTestAlert','NtTraceControl',
 'NtTraceEvent','NtTranslateFilePath','NtUnloadDriver','NtUnloadKey','NtUnloadKey2','NtUnloadKeyEx',
 'NtUnlockFile','NtUnlockRegistryKey','NtUnlockVirtualMemory','NtUnmapViewOfSection','NtVdmControl',
 'NtWaitForDebugEvent','NtWaitForKeyedEvent','NtWaitForMultipleObjects','NtWaitForMultipleObjects32',
 'NtWaitForSingleObject','NtWaitForWorkByWorkerFactory','NtWaitHighEventPair','NtWaitLowEventPair',
 'NtWriteFile','NtWriteFileGather','NtWriteRequestData','NtWriteVirtualMemory','NtYieldExecution',
]

# ---- Nt olmayan gerçek Win7 ntdll export'ları ----
WIN7_NT_OTHER = [
 # Ki*
 'KiUserApcDispatcher','KiUserCallbackDispatcher','KiUserExceptionDispatcher',
 # Ldr*
 'LdrDisableThreadCalloutsForDll','LdrEnumResources','LdrFindEntryForAddress',
 'LdrFindResourceDirectory_U','LdrFindResource_U','LdrGetDllHandle','LdrGetDllHandleByName',
 'LdrGetDllHandleEx','LdrGetProcedureAddress','LdrGetProcedureAddressEx','LdrInitializeThunk',
 'LdrLoadDll','LdrLockLoaderLock','LdrOpenImageFileOptionsKey','LdrProcessRelocationBlock',
 'LdrQueryImageFileExecutionOptions','LdrQueryProcessModuleInformation','LdrRegisterDllNotification',
 'LdrResolveDelayLoadedAPI','LdrSetDllDirectory','LdrShutdownProcess','LdrShutdownThread',
 'LdrUnloadDll','LdrUnlockLoaderLock','LdrUnregisterDllNotification','LdrVerifyImageMatchesChecksum',
 # Csr*
 'CsrAllocateCaptureBuffer','CsrAllocateMessagePointer','CsrCaptureMessageBuffer',
 'CsrCaptureMessageString','CsrCaptureTimeout','CsrClientCallServer','CsrClientConnectToServer',
 'CsrFreeCaptureBuffer','CsrIdentifyAlertableThread','CsrNewThread','CsrProbeForWrite',
 'CsrSetPriorityClass',
 # Dbg*
 'DbgBreakPoint','DbgBreakPointWithStatus','DbgPrint','DbgPrintEx','DbgPrintReturnControlC',
 'DbgPrompt','DbgUiConnectToDbg','DbgUiContinue','DbgUiConvertStateChangeStructure',
 'DbgUiDebugActiveProcess','DbgUiGetThreadDebugObject','DbgUiIssueRemoteBreakin',
 'DbgUiRemoteBreakin','DbgUiSetThreadDebugObject','DbgUiStopDebugging','DbgUserBreakPoint',
 # Etw*
 'EtwActivityIdControl','EtwEnumerateProcessRegGuids','EtwEventActivityIdControl',
 'EtwEventEnabled','EtwEventRegister','EtwEventUnregister','EtwEventWrite','EtwEventWriteString',
 'EtwEventWriteTransfer','EtwGetTraceEnableFlags','EtwGetTraceEnableLevel','EtwGetTraceLoggerHandle',
 'EtwNotificationRegister','EtwNotificationUnregister','EtwProviderEnabled',
 'EtwRegisterSecurityProvider','EtwRegisterTraceGuidsW','EtwSendNotification','EtwSetMark',
 'EtwTraceMessage','EtwTraceMessageVa','EtwUnregisterTraceGuids',
 # CRT / misc
 'memcpy','memmove','memset','memcmp','strlen','strcpy','strcmp','strcat','strchr','strstr',
 'toupper','tolower','_alldiv','_allmul','_allrem','_allshl','_allshr','_aulldiv','_aullrem',
 '_aullshl','_aullshr','_chkstk','_ftol','_iob','_snprintf','_stricmp','_strlwr','_strnicmp',
 '_strnset','_strrev','_strset','_strupr','_vsnprintf','_wcsicmp','_wcslwr','_wcsnicmp',
 '_wcsnset','_wcsrev','_wcsset','_wcsupr','qsort','bsearch','iswalpha','iswctype','iswdigit',
 'iswlower','iswspace','iswupper','towlower','towupper',
 # Rtl* — soyut (gerçek Win7'de ~480 adet; en bilinen ~380'i burada)
 'RtlAbortRXcp','RtlActivateActivationContext','RtlActivateActivationContextEx',
 'RtlActivateActivationContextUnsafeFast','RtlAddAccessAllowedAce','RtlAddAccessAllowedAceEx',
 'RtlAddAccessAllowedObjectAce','RtlAddAccessDeniedAce','RtlAddAccessDeniedAceEx',
 'RtlAddAccessDeniedObjectAce','RtlAddAce','RtlAddActionStart','RtlAddAtomToAtomTable',
 'RtlAddAttributeAction','RtlAddVectoredContinueHandler','RtlAddVectoredExceptionHandler',
 'RtlAddressInSectionTable','RtlAdjustPrivilege','RtlAllocateActivationContextStack',
 'RtlAllocateAndInitializeSid','RtlAllocateHandle','RtlAllocateHeap','RtlAnsiCharToUnicodeChar',
 'RtlAnsiStringToUnicodeSize','RtlAnsiStringToUnicodeString','RtlAppendAsciizToString',
 'RtlAppendStringToString','RtlAppendUnicodeStringToString','RtlAppendUnicodeToString',
 'RtlApplyRXcp','RtlApplicationVerifierStop','RtlAreAllAccessesGranted','RtlAreAnyAccessesGranted',
 'RtlAreBitsClear','RtlAreBitsSet','RtlAssert','RtlCaptureContext','RtlCaptureStackBackTrace',
 'RtlCharToInteger','RtlCheckRegistryKey','RtlClearAllBits','RtlClearBits','RtlCompactHeap',
 'RtlCompareMemory','RtlCompareMemoryUlong','RtlCompareString','RtlCompareUnicodeString',
 'RtlCompressBuffer','RtlConsoleMultiByteToUnicodeN','RtlConvertExclusiveToShared',
 'RtlConvertLCIDToString','RtlConvertSidToUnicodeString','RtlConvertSharedToExclusive',
 'RtlCopyMemory','RtlCopySecurityDescriptor','RtlCopySid','RtlCopyString','RtlCopyUnicodeString',
 'RtlCreateAcl','RtlCreateActivationContext','RtlCreateAndSetSD','RtlCreateAtomTable',
 'RtlCreateEnvironment','RtlCreateHeap','RtlCreateProcessParameters','RtlCreateQueryDebugBuffer',
 'RtlCreateRegistryKey','RtlCreateSecurityDescriptor','RtlCreateUnicodeString',
 'RtlCreateUnicodeStringFromAsciiz','RtlCutoverTimeToSystemTime','RtlDecompressBuffer',
 'RtlDecodePointer','RtlDecodeSystemPointer','RtlDelete','RtlDeleteAce',
 'RtlDeleteAtomFromAtomTable','RtlDeleteCriticalSection','RtlDeleteElementGenericTable',
 'RtlDeleteElementGenericTableAvl','RtlDeleteNoSplay','RtlDeleteRegistryValue',
 'RtlDeleteSecurityObject','RtlDeregisterSecureMemoryCacheCallback','RtlDeregisterWait',
 'RtlDeregisterWaitEx','RtlDestroyAtomTable','RtlDestroyEnvironment','RtlDestroyHandleTable',
 'RtlDestroyHeap','RtlDestroyProcessParameters','RtlDestroyQueryDebugBuffer',
 'RtlDetermineDosPathNameType_U','RtlDisableThreadProfiling','RtlDosApplyFileIsolationRedirection_Ustr',
 'RtlDosPathNameToNtPathName_U','RtlDosPathNameToNtPathName_U_WithStatus','RtlDosSearchPath_U',
 'RtlDosSearchPath_Ustr','RtlDowncaseUnicodeChar','RtlDowncaseUnicodeString','RtlDumpResource',
 'RtlDuplicateUnicodeString','RtlEmptyAtomTable','RtlEnableEarlyCriticalSectionDeletion',
 'RtlEncodePointer','RtlEncodeSystemPointer','RtlEnterCriticalSection','RtlEnumProcessHeaps',
 'RtlEnumerateGenericTable','RtlEnumerateGenericTableAvl','RtlEnumerateGenericTableLikeADirectory',
 'RtlEnumerateGenericTableWithoutSplaying','RtlEnumerateGenericTableWithoutSplayingAvl',
 'RtlEqualComputerName','RtlEqualDomainName','RtlEqualLuid','RtlEqualPrefixSid','RtlEqualSid',
 'RtlEqualString','RtlEqualUnicodeString','RtlExpandEnvironmentStrings_U','RtlExtendedIntegerMultiply',
 'RtlExtendedLargeIntegerDivide','RtlExtendedMagicDivide','RtlFillMemory','RtlFillMemoryUlong',
 'RtlFillMemoryUlonglong','RtlFindClearBits','RtlFindClearBitsAndSet','RtlFindClearRuns',
 'RtlFindLastBackwardRunClear','RtlFindLeastSignificantBit','RtlFindLongestRunClear',
 'RtlFindMostSignificantBit','RtlFindNextForwardRunClear','RtlFindSetBits','RtlFindSetBitsAndClear',
 'RtlFirstFreeAce','RtlFormatCurrentUserKeyPath','RtlFormatMessage','RtlFreeAnsiString',
 'RtlFreeHeap','RtlFreeOemString','RtlFreeSid','RtlFreeUnicodeString',
 'RtlGenerateAlternativeNameKey','RtlGetActiveActivationContext','RtlGetCompressionWorkSpaceSize',
 'RtlGetControlSecurityDescriptor','RtlGetCriticalSectionRecursionCount','RtlGetCurrentDirectory_U',
 'RtlGetCurrentPeb','RtlGetCurrentProcessorNumber','RtlGetDaclSecurityDescriptor',
 'RtlGetElementGenericTable','RtlGetElementGenericTableAvl','RtlGetExePath',
 'RtlGetFullPathName_U','RtlGetFullPathName_Ustr','RtlGetFullPathName_UstrEx',
 'RtlGetGroupSecurityDescriptor','RtlGetIntegerAtom','RtlGetLastNtStatus','RtlGetLastError',
 'RtlGetLongestNtPathLength','RtlGetNativeSystemInfo','RtlGetNtGlobalFlag','RtlGetNtProductType',
 'RtlGetOwnerSecurityDescriptor','RtlGetProcessHeaps','RtlGetProcessPreferredUILanguages',
 'RtlGetSaclSecurityDescriptor','RtlGetSearchPath','RtlGetSetThreadErrorMode',
 'RtlGetSystemTime','RtlGetThreadErrorMode','RtlGetThreadPreferredUILanguages','RtlGetUILanguageInfo',
 'RtlGetUserInfoHeap','RtlGetVersion','RtlGetVolumeInformationToName','RtlGuidToString',
 'RtlHashUnicodeString','RtlIdentifierAuthoritySid','RtlIdnToAscii','RtlIdnToNameprepUnicode',
 'RtlIdnToUnicode','RtlImageDirectoryEntryToData','RtlImageNtHeader','RtlImageRvaToSection',
 'RtlImageRvaToVa','RtlInitAnsiString','RtlInitAnsiStringEx','RtlInitCodePageTable',
 'RtlInitNlsTables','RtlInitString','RtlInitUnicodeString','RtlInitUnicodeStringEx',
 'RtlInitializeAtomTable','RtlInitializeBitMap','RtlInitializeContext',
 'RtlInitializeCriticalSection','RtlInitializeCriticalSectionAndSpinCount',
 'RtlInitializeGenericTable','RtlInitializeGenericTableAvl','RtlInitializeHandleTable',
 'RtlInitializeRXact','RtlInitializeSListHead','RtlInitializeSid',
 'RtlInsertElementGenericTable','RtlInsertElementGenericTableAvl',
 'RtlInsertElementGenericTableFullAvl','RtlInt64ToUnicodeString','RtlIntegerToChar',
 'RtlIntegerToUnicodeString','RtlIsDosDeviceName_U','RtlIsGenericTableEmpty',
 'RtlIsGenericTableEmptyAvl','RtlIsNameLegalDOS8Dot3','RtlIsTextUnicode','RtlIsValidIndexHandle',
 'RtlIsValidOemCharacter','RtlKnownExceptionFilter','RtlLCIDToLocaleName','RtlLargeIntegerAdd',
 'RtlLargeIntegerArithmeticShift','RtlLargeIntegerDivide','RtlLargeIntegerNegate',
 'RtlLargeIntegerShiftLeft','RtlLargeIntegerShiftRight','RtlLargeIntegerSubtract',
 'RtlLargeIntegerToChar','RtlLeaveCriticalSection','RtlLengthRequiredSid',
 'RtlLengthSecurityDescriptor','RtlLengthSid','RtlLoadString','RtlLocalTimeToSystemTime',
 'RtlLocaleNameToLcid','RtlLockHeap','RtlLockMemoryStreamRegion','RtlLogStackBackTrace',
 'RtlMakeSelfRelativeSD','RtlMapGenericMask','RtlMapSecurityErrorToNtStatus','RtlMoveMemory',
 'RtlNtPathNameToDosPathName','RtlNtStatusToDosError','RtlNtStatusToDosErrorNoTeb',
 'RtlNumberGenericTableElements','RtlNumberGenericTableElementsAvl','RtlNumberOfClearBits',
 'RtlNumberOfSetBits','RtlNumberOfSetBitsUlongPtr','RtlOemStringToUnicodeSize',
 'RtlOemStringToUnicodeString','RtlOemToUnicodeN','RtlOpenCurrentUser','RtlPcToFileHeader',
 'RtlPinAtomInAtomTable','RtlPopFrame','RtlPrefixString','RtlPrefixUnicodeString','RtlProtectHeap',
 'RtlQueryAtomInAtomTable','RtlQueryDepthSList','RtlQueryEnvironmentVariable_U',
 'RtlQueryInformationActivationContext','RtlQueryProcessDebugInformation','RtlQueryRegistryValues',
 'RtlQueryTagHeap','RtlQueryThreadProfiling','RtlQueryTimerResolution','RtlQueryTimeZoneInformation',
 'RtlQueryWin31Files','RtlRaiseException','RtlRaiseStatus','RtlRandom','RtlRandomEx',
 'RtlReAllocateHeap','RtlReadNtSymbolicLinkObject','RtlRealPredecessor','RtlRealSuccessor',
 'RtlRegisterSecureMemoryCacheCallback','RtlRegisterWait','RtlReleaseActivationContext',
 'RtlReleaseRelativeName','RtlRemoteCall','RtlRemoveEntrySList','RtlRestoreLastWin32Error',
 'RtlRunOnceBeginInitialize','RtlRunOnceComplete','RtlRunOnceExecuteOnce',
 'RtlSecondsSince1970ToTime','RtlSecondsSince1980ToTime','RtlSelfRelativeToAbsoluteSD',
 'RtlSelfRelativeToAbsoluteSD2','RtlSetAllBits','RtlSetBits','RtlSetCriticalSectionSpinCount',
 'RtlSetCurrentDirectory_U','RtlSetCurrentEnvironment','RtlSetDaclSecurityDescriptor',
 'RtlSetEnvironmentVariable','RtlSetGroupSecurityDescriptor','RtlSetHeapInformation',
 'RtlSetIoCompletionCallback','RtlSetLastWin32Error',
 'RtlSetLastWin32ErrorAndNtStatusFromNtStatus','RtlSetMemoryStreamMethods',
 'RtlSetOwnerSecurityDescriptor','RtlSetProcessIsCritical','RtlSetProcessPreferredUILanguages',
 'RtlSetSaclSecurityDescriptor','RtlSetSearchPathMode','RtlSetThreadErrorMode',
 'RtlSetThreadIsCritical','RtlSetThreadPreferredUILanguages','RtlSetThreadPoolStartFunc',
 'RtlSetTimer','RtlSetTimeZoneInformation','RtlSetUnhandledExceptionFilter','RtlSplay',
 'RtlStartRXact','RtlStatMemoryStream','RtlStringFromGUID','RtlSubAuthorityCountSid',
 'RtlSubAuthoritySid','RtlSubString','RtlSystemTimeToLocalTime','RtlTimeFieldsToTime',
 'RtlTimeToElapsedTimeFields','RtlTimeToSecondsSince1970','RtlTimeToSecondsSince1980',
 'RtlTimeToTimeFields','RtlTryEnterCriticalSection','RtlUlongByteSwap','RtlUlonglongByteSwap',
 'RtlUnhandledExceptionFilter','RtlUnhandledExceptionFilter2','RtlUnicodeStringToAnsiSize',
 'RtlUnicodeStringToAnsiString','RtlUnicodeStringToCountedOemString',
 'RtlUnicodeStringToInteger','RtlUnicodeStringToOemSize','RtlUnicodeStringToOemString',
 'RtlUnicodeToMultiByteN','RtlUnicodeToMultiByteSize','RtlUnicodeToOemN','RtlUniform',
 'RtlUnlockHeap','RtlUnwind','RtlUpcaseUnicodeChar','RtlUpcaseUnicodeString',
 'RtlUpcaseUnicodeStringToCountedOemString','RtlUpcaseUnicodeStringToOemString',
 'RtlUpcaseUnicodeToMultiByteN','RtlUpcaseUnicodeToOemN','RtlUpdateClonedCriticalSection',
 'RtlUpdateTimer','RtlUpperString','RtlUshortByteSwap','RtlValidateHeap',
 'RtlValidateProcessHeaps','RtlValidateUnicodeString','RtlVerifyVersionInfo','RtlWalkHeap',
 'RtlWalkFrameChain','RtlWriteRegistryValue','RtlZeroHeap','RtlZeroMemory',
 'RtlxAnsiStringToUnicodeSize','RtlxOemStringToUnicodeSize','RtlxUnicodeStringToAnsiSize',
 'RtlxUnicodeStringToOemSize',
]

# ---- Nt API arg boyutları (ret imm16 = argc*4) ----
NT_ARGC = {
 'ntacceptconnectport':7,'ntaccesscheck':5,'ntaccesscheckandauditalarm':6,'ntaccesscheckbytype':7,
 'ntallocatevirtualmemory':6,'ntalertresumethread':2,'ntalertthread':1,'ntcanceliofile':2,
 'ntcanceliofileex':3,'ntcanceltimer':3,'ntclearevent':1,'ntclose':1,'ntcontinue':2,
 'ntcreatedebugobject':4,'ntcreatedirectoryobject':3,'ntcreateevent':5,'ntcreatefile':11,
 'ntcreateiocompletion':4,'ntcreatejobobject':3,'ntcreatekey':7,'ntcreatekeyedevent':4,
 'ntcreatemailslotfile':8,'ntcreatemutant':4,'ntcreatenamedpipefile':14,'ntcreatepagingfile':3,
 'ntcreateport':5,'ntcreateprivatenamespace':4,'ntcreateprocess':8,'ntcreateprocessex':9,
 'ntcreateprofile':9,'ntcreatesection':7,'ntcreatesemaphore':5,'ntcreatesymboliclinkobject':3,
 'ntcreatethread':8,'ntcreatethreadex':11,'ntcreatetimer':4,'ntcreatetoken':13,
 'ntcreatetokenex':14,'ntcreateuserprocess':11,'ntcreatewaitableport':5,
 'ntcreateworkerfactory':7,'ntdelayexecution':2,'ntdeleteatom':2,'ntdeletefile':1,'ntdeletekey':1,
 'ntdeletevaluekey':2,'ntdeviceiocontrolfile':10,'ntduplicateobject':7,'ntduplicatetoken':6,
 'ntenumeratekey':6,'ntenumeratevaluekey':6,'ntfiltertoken':6,'ntfindatom':3,
 'ntflushbuffersfile':2,'ntflushinstructioncache':3,'ntflushkey':1,'ntflushvirtualmemory':3,
 'ntfreevirtualmemory':4,'ntfscontrolfile':10,'ntgetcontextthread':2,'ntgetwrite watch':4,
 'ntimpersonatethread':3,'ntloadkey':2,'ntlockfile':10,'ntlockvirtualmemory':4,
 'ntmapviewofsection':10,'ntnotifychangedirectoryfile':9,'ntnotifychangekey':10,
 'ntopenchannel':3,'ntopendebugobject':3,'ntopendirectoryobject':3,'ntopenevent':3,
 'ntopeneventpair':3,'ntopenfile':6,'ntopeniocompletion':3,'ntopenjobobject':3,'ntopenkey':3,
 'ntopenkeyedevent':3,'ntopenmailslotfile':3,'ntopenmutant':3,'ntopenprocess':4,
 'ntopenprocess token':3,'ntopenprocesstokenex':4,'ntopensection':4,'ntopensemaphore':3,
 'ntopensession':3,'ntopensymboliclinkobject':3,'ntopenthread':4,'ntopenthread token':3,
 'ntopenthreadtokenex':4,'ntopentimer':3,'ntprotectvirtualmemory':5,'ntpulsee event':1,
 'ntqueryattributesfile':2,'ntquerydebugfilterstate':2,'ntquerydefaultlocale':2,
 'ntquerydefaultuilanguage':1,'ntquerydirectoryfile':11,'ntquerydirectoryobject':7,
 'ntqueryevent':5,'ntqueryfullattributesfile':2,'ntqueryinformationatom':5,
 'ntqueryinformationfile':5,'ntqueryinformationjobobject':5,'ntqueryinformationport':5,
 'ntqueryinformationprocess':5,'ntqueryinformationthread':5,'ntqueryinformationtoken':5,
 'ntqueryintervalprofile':2,'ntqueryiocompletion':5,'ntquerykey':5,'ntquerymultiplevaluekey':6,
 'ntquerymutant':5,'ntqueryobject':5,'ntqueryperformancecounter':2,'ntqueryquota informationfile':5,
 'ntquerysection':5,'ntquerysecurityobject':5,'ntquerysemaphore':5,'ntquerysymboliclinkobject':3,
 'ntquerysystemenvironmentvalue':4,'ntquerysystemenvironmentvalueex':5,
 'ntquerysysteminformation':4,'ntquerysysteminformationex':5,'ntquerysystemtime':1,
 'ntquerytimer':5,'ntquerytimerresolution':3,'ntqueryvaluekey':6,'ntqueryvirtualmemory':6,
 'ntqueryvolumeinformationfile':5,'ntqueryworkerfactory':5,'ntqueueapcthread':3,
 'ntqueueapcthreadex':4,'ntraiseexception':3,'ntraiseharderror':6,'ntreadfile':9,
 'ntreadfilescatter':9,'ntreadrequestdata':6,'ntreadvirtualmemory':5,'ntreleasekeyedevent':4,
 'ntreleasemutant':2,'ntreleasesemaphore':3,'ntremoveiocompletion':5,'ntremoveprocessdebug':2,
 'ntreplacekey':3,'ntreplyport':2,'ntreplywaitreceiveport':4,'ntreplywaitreplyport':2,
 'ntrequestport':2,'ntrequestwaitreplyport':3,'ntresetevent':2,'ntresetwritewatch':3,
 'ntrestorekey':3,'ntresumethread':2,'ntsavekey':2,'ntsecureconnectport':9,'ntsetcontextthread':2,
 'ntsetdebugfilterstate':3,'ntsetdefaultlocale':2,'ntsetdefaultuilanguage':1,'ntseteafile':5,
 'ntsetevent':2,'ntseteventboostpriority':1,'ntsetinformationdebugobject':5,
 'ntsetinformationfile':5,'ntsetinformationjobobject':5,'ntsetinformationkey':4,
 'ntsetinformationobject':4,'ntsetinformationprocess':4,'ntsetinformationthread':4,
 'ntsetinformationtoken':4,'ntsetinformationworkerfactory':5,'ntsetintervalprofile':2,
 'ntsetiocompletion':5,'ntsetldtentries':4,'ntsetquota informationfile':5,'ntsetsecurityobject':4,
 'ntsetsystemenvironmentvalue':3,'ntsetsysteminformation':3,'ntsetsystempowerstate':3,
 'ntsetsystemtime':2,'ntsetthreadexecutionstate':1,'ntsettimer':7,'ntsettimerex':6,
 'ntsetuuidseed':1,'ntsetvaluekey':6,'ntsetvolumeinformationfile':5,
 'ntsignalandwaitforsingleobject':3,'ntsignalandwaitforsingleobjectex':4,'ntstartprofile':2,
 'ntstopprofile':2,'ntsuspendthread':2,'ntsystemdebugcontrol':5,'ntterminatejobobject':3,
 'ntterminateprocess':2,'ntterminatethread':2,'nttestalert':1,'nttraceevent':4,
 'ntunloadkey':1,'ntunloadkeyex':2,'ntunlockfile':5,'ntunlockvirtualmemory':4,
 'ntunmapviewofsection':2,'ntwaitfordebugevent':4,'ntwaitforkeyedevent':4,
 'ntwaitformultipleobjects':5,'ntwaitforsingleobject':3,'ntwaitforworkbyworkerfactory':5,
 'ntwritefile':9,'ntwritefilegather':9,'ntwriterequestdata':6,'ntwritevirtualmemory':5,
 'ntyieldexecution':0,'ntcurrentteb':0,'ntgetcurrentprocessornumber':0,
 'ntcallbackreturn':3,'ntdisplaystring':1,'ntflushwritebuffer':0,'nttestalert':1,
}

def _argc_for(name):
    return NT_ARGC.get(name.lower(), 6)

KSD_BASE = 0x7FFE0000

def build_win7_ntdll(base, n_funcs_total=1729, map_size=0x80000):
    """Gerçekçi Win7 SP1 x86 ntdll imajı üret.
    Dönen: (img_bytes, stub_map, syscall_map, meta)
      stub_map: isim → stub VA (Rtl* vb. için — shim_map'e kaydedilecek)
      syscall_map: SSN → isim (Nt* ve Zw* — sysenter dispatch için)
    """
    nt_names = WIN7_X86_NT                    # SSN = indeks
    all_names = sorted(set(nt_names + [n.replace('Nt', 'Zw', 1) for n in nt_names]
                           + WIN7_NT_OTHER))
    N = len(all_names)

    img = bytearray(map_size)
    FUNCS_RVA = 0x1100
    NAMES_RVA = (FUNCS_RVA + n_funcs_total*4 + 3) & ~3
    ORDS_RVA  = (NAMES_RVA + N*4 + 1) & ~1
    STR_RVA   = (ORDS_RVA + N*2 + 3) & ~3
    STUB_RVA  = (STR_RVA + 0x9000 + 15) & ~15     # isimler için 36KB pay

    # --- PE başlığı ---
    img[0:2] = b'MZ'
    struct.pack_into('<I', img, 0x3C, 0x40)
    pe = 0x40
    img[pe:pe+4] = b'PE\0\0'
    struct.pack_into('<H', img, pe+4, 0x14c)
    struct.pack_into('<H', img, pe+6, 1)
    struct.pack_into('<H', img, pe+20, 0xE0)
    struct.pack_into('<H', img, pe+22, 0x2102)
    opt = pe+24
    struct.pack_into('<H', img, opt, 0x10B)
    struct.pack_into('<I', img, opt+28, base)
    struct.pack_into('<I', img, opt+56, map_size)
    struct.pack_into('<II', img, opt+96, 0x1000, 0x28 + n_funcs_total*4 + N*10 + 0x9000)
    sec = pe + 24 + 0xE0
    img[sec:sec+8] = b'.text\0\0\0'
    struct.pack_into('<IIII', img, sec+8, map_size-0x1000, 0x1000, map_size-0x1000, 0x1000)
    struct.pack_into('<I', img, sec+36, 0x60000020)

    # --- export directory ---
    EXP = 0x1000
    dll_name = 'ntdll.dll'
    struct.pack_into('<I', img, EXP+0, 0)
    struct.pack_into('<I', img, EXP+4, 0x4CE7B116)   # Win7 SP1 zaman damgası
    struct.pack_into('<H', img, EXP+8, 6); struct.pack_into('<H', img, EXP+10, 1)
    struct.pack_into('<I', img, EXP+12, STR_RVA)     # Name RVA (dll adı ilk string)
    struct.pack_into('<I', img, EXP+16, 1)           # OrdinalBase
    struct.pack_into('<I', img, EXP+20, n_funcs_total)   # NumberOfFunctions = 1729
    struct.pack_into('<I', img, EXP+24, N)           # NumberOfNames
    struct.pack_into('<I', img, EXP+28, FUNCS_RVA)
    struct.pack_into('<I', img, EXP+32, NAMES_RVA)
    struct.pack_into('<I', img, EXP+36, ORDS_RVA)

    # --- isim stringleri ---
    str_off = STR_RVA + len(dll_name) + 1
    stub_map = {}
    ssn_of_name = {}
    # SSN eşlemesi: Nt* → indeks; Zw* → Nt ikizinin SSN'si
    for i, n in enumerate(nt_names):
        ssn_of_name[n] = i
    for i, n in enumerate(nt_names):
        ssn_of_name['Zw' + n[2:]] = i

    cur_stub = STUB_RVA
    KiFastSystemCall_rva = None
    syscall_va = {}   # Nt*/Zw* isim → stub VA (GetProcAddress yolu için)
    for i, name in enumerate(all_names):
        nb = name.encode() + b'\0'
        img[str_off:str_off+len(nb)] = nb
        struct.pack_into('<I', img, NAMES_RVA + i*4, str_off)
        struct.pack_into('<H', img, ORDS_RVA + i*2, i)
        is_syscall = name in ssn_of_name and (name.startswith('Nt') or name.startswith('Zw')) \
                     and name in set(nt_names) | set('Zw'+n[2:] for n in nt_names)
        if name == 'NtCurrentTeb':
            # gerçek: mov eax, fs:[0x18] ; ret — syscall DEĞİL
            stub = b'\x64\xA1\x18\x00\x00\x00\xC3'
            img[cur_stub:cur_stub+len(stub)] = stub
            syscall_va[name] = base + cur_stub
        elif is_syscall:
            ssn = ssn_of_name[name]
            argc = _argc_for('nt' + name[2:].lower() if name.startswith('Zw') else name.lower())
            # Gerçek Win7 x86 syscall stub:
            #   mov eax, SSN ; mov edx, 0x7FFE0300 ; call [edx] ; ret argc*4
            stub = b'\xB8' + struct.pack('<I', ssn) + b'\xBA\x00\x03\xFE\x7F' + b'\xFF\x12'
            stub += b'\xC2' + struct.pack('<H', argc*4) if argc else b'\xC3'
            img[cur_stub:cur_stub+len(stub)] = stub
            syscall_va[name] = base + cur_stub
        else:
            prologue = bytes([
                0x8B, 0xFF, 0x55, 0x8B, 0xEC, 0x6A, 0xFF,
                0x68, 0x10, 0x00, 0x00, 0x10,
                0x64, 0xA1, 0x00, 0x00, 0x00, 0x00,
            ]) + b'\xC3'
            img[cur_stub:cur_stub+len(prologue)] = prologue
            stub_map[name] = base + cur_stub
        struct.pack_into('<I', img, FUNCS_RVA + i*4, cur_stub)
        str_off += len(nb)
        # stub aralığı: syscall 13 bayt / prologue 19 bayt → 32 bayt hizalı (çakışma YOK)
        cur_stub = (cur_stub + 32) & ~15
    # ordinal-only fonksiyon girdileri (isimli N..1728): dummy ret stub
    dummy_rva = cur_stub
    img[dummy_rva:dummy_rva+1] = b'\xC3'
    for j in range(N, n_funcs_total):
        struct.pack_into('<I', img, FUNCS_RVA + j*4, dummy_rva)
    # KiFastSystemCall: gerçek baytlar (mov edx,esp; sysenter; ret)
    kfs = dummy_rva + 16
    img[kfs:kfs+5] = b'\x8B\xD4\x0F\x34\xC3'
    KiFastSystemCall_rva = kfs

    meta = dict(base=base, n_names=N, n_funcs=n_funcs_total, map_size=map_size,
                kfs_va=base + kfs, str_rva=STR_RVA, stub_rva=STUB_RVA,
                funcs_rva=FUNCS_RVA, names_rva=NAMES_RVA, ords_rva=ORDS_RVA,
                ssn={name: ssn for name, ssn in ssn_of_name.items() if name in all_names},
                syscall_va=syscall_va)
    return bytes(img[:((cur_stub + 0x1000 + 0xFFF) & ~0xFFF)]), stub_map, meta

def build_ksd(kfs_va, build=7601):
    """KUSER_SHARED_DATA kullanıcı sayfası (0x7FFE0000).
    Kritik alan: +0x300 SystemCall = KiFastSystemCall VA."""
    ksd = bytearray(0x1000)
    # NtMajorVersion=6 (+0x26C), NtMinorVersion=1 (+0x270)
    struct.pack_into('<I', ksd, 0x26C, 6)
    struct.pack_into('<I', ksd, 0x270, 1)
    # SystemCall (+0x300)
    struct.pack_into('<I', ksd, 0x300, kfs_va)
    # TickCount alanları (+0x320)
    struct.pack_into('<II', ksd, 0x320, 0x00100000, 0x0FA00000)
    return bytes(ksd)

if __name__ == '__main__':
    img, stubs, meta = build_win7_ntdll(0x77C00000)
    print(f"isim: {meta['n_names']}, fonksiyon: {meta['n_funcs']}, boyut: {len(img):,}")
    print(f"KiFastSystemCall: 0x{meta['kfs_va']:08x}")
    print(f"SSN örnekleri: NtContinue={meta['ssn']['NtContinue']:#x} "
          f"NtRaiseException={meta['ssn']['NtRaiseException']:#x} "
          f"NtOpenFile={meta['ssn']['NtOpenFile']:#x}")
    # doğrulama: export tablosunu oku
    import struct as st
    e = 0x1000
    nf = st.unpack_from('<I', img, e+20)[0]
    nn = st.unpack_from('<I', img, e+24)[0]
    names_rva = st.unpack_from('<I', img, e+32)[0]
    print(f"NumberOfFunctions={nf}, NumberOfNames={nn}")
    # binary search simülasyonu: NtRaiseException aranıyor
    target = 'NtRaiseException'
    lo, hi, probes = 0, nn-1, []
    while lo <= hi:
        mid = (lo+hi)//2
        nrva = st.unpack_from('<I', img, names_rva+mid*4)[0]
        end = img.index(b'\0', nrva)
        nm = img[nrva:end].decode()
        probes.append(nm)
        if nm == target:
            print(f"binary search BULDU: indeks {mid} — problar: {probes}")
            break
        if nm < target: lo = mid+1
        else: hi = mid-1
    # KSD
    ksd = build_ksd(meta['kfs_va'])
    print(f"KSD 0x7FFE0300 = 0x{st.unpack_from('<I', ksd, 0x300)[0]:08x}")
